"""`period`: the runs of one calendar bucket pooled, the record of its comparison with the bucket before on the cells both
buckets share, each headline of that record labelled (labels.py), and the material the report is written from."""

import datetime as dt
import re
from collections import Counter, defaultdict

from .common import (FIGURE_FLOOR, RUN_FLOOR, Refused, Study, domain_of, fmt_decimal, fmt_percent, first_mention,
                     folded, is_owned, load_json, match_key, mean, mentions, parse_time, prose, public_name,
                     require_language, studied, write_json, write_text)
from . import schema
from .adopt import criteria_hash
from .replace import applied, changed_since, left_out, pair_question, record, unanswered, without
from .ingest import resettle
from . import labels
from .since import changes as since_changes
from .facts import READ, held, holds, run_day, unreadable
from .insights import (EPS, TOP_SOURCES, classify, episodes, fact_cell, fact_terms, page_of, readings, reset,
                       says_missing, top_sources)


# The schedules on which a week with no completed run is a gap.
WEEKS_CHECKED = ("daily", "weekly")
# Where a period counted the names in its answers, recorded as its `names_counted_in`: the text, without link addresses
# (`common.prose`). A period without the record counted them anywhere in the answer, links included.
NAMES_IN = "prose"
# The sizes a period's calendar bucket can take (study.json `bucket`); a study that sets none reports by month.
BUCKETS = ("week", "month", "quarter")
DEFAULT_BUCKET = "month"
# The figures `record` gives on the cells two buckets share.
METRICS = ("mean", "presence", "favourable", "current")
# A first report rebuilds this many buckets before its own from the project's runs: the record's bucket before is the
# latest of them, and the chart of the record draws them all.
REBUILT = 4


class BelowFloor(Exception):
    """No run left in the period once runs under the judged floor are left out; exit code 4."""


def bucket_size(study):
    """The study's bucket: `week` (ISO, from Monday), `month` or `quarter`; a month when study.json sets none."""
    size = study.get("bucket") or DEFAULT_BUCKET
    if size not in BUCKETS:
        raise Refused(f"bucket in study.json is {size!r}: write week, month or quarter, or leave it out for a month")
    return size


def _start_of(day, size):
    """The first day of the bucket of `size` that holds the day `day`."""
    if size == "week":
        return day - dt.timedelta(days=day.weekday())
    return day.replace(month=day.month - (day.month - 1) % 3 if size == "quarter" else day.month, day=1)


def _shift(start, size, n):
    """The first day of the bucket `n` buckets after the one starting on `start`."""
    if size == "week":
        return start + dt.timedelta(days=7 * n)
    months = start.year * 12 + start.month - 1 + n * (3 if size == "quarter" else 1)
    return dt.date(months // 12, months % 12 + 1, 1)


def _midnight(day):
    return dt.datetime.combine(day, dt.time(), dt.timezone.utc)


def buckets(date, size, count=REBUILT):
    """[start, end) of the latest bucket of `size` complete by the end of the day `date`, then of the `count` buckets
    before it, as times at UTC midnight."""
    end = _start_of(dt.date.fromisoformat(date) + dt.timedelta(days=1), size)
    out = []
    for _ in range(count + 1):
        start = _shift(end, size, -1)
        out.append((_midnight(start), _midnight(end)))
        end = start
    return out


def _stamp(at):
    return at.isoformat().replace("+00:00", "Z")


def bucket_entry(bounds, size):
    """A bucket as a period file records it: its size, its start and its end, the end left out."""
    return {"size": size, "start": _stamp(bounds[0]), "end": _stamp(bounds[1])}


def bucket_name(bounds, size):
    """`month 2026-02, 2026-02-01 to 2026-02-28`: a bucket as the operator reads it."""
    start, last = bounds[0].date(), (bounds[1] - dt.timedelta(days=1)).date()
    label = {"week": "ISO week {}-W{:02d}".format(*start.isocalendar()[:2]), "month": f"month {start:%Y-%m}",
             "quarter": f"quarter {start.year}-Q{(start.month - 1) // 3 + 1}"}[size]
    return f"{label}, {start} to {last}"


def report_bucket(folder, entry, size):
    """The [start, end) of the bucket a recorded report covers: its period file's, or, for a period built before buckets,
    the latest bucket complete by its date."""
    path = folder.path("history", "periods", f"{entry['date']}.json")
    found = load_json(path).get("bucket") if path.is_file() else None
    if found:
        return parse_time(found["start"]), parse_time(found["end"])
    return buckets(entry["date"], size, 0)[0]


def reported(folder, date, size, through=False):
    """The latest report before `date` (with `through`, on it too) when it covers the latest bucket complete by `date`
    or a later one: that bucket is reported, and nothing is built until the next one completes. None otherwise."""
    entries = [e for e in folder.reports() if e["date"] < date or (through and e["date"] == date)]
    if not entries:
        return None
    last = entries[-1]
    return last if buckets(date, size, 0)[0][0] < report_bucket(folder, last, size)[1] else None


def nothing_to_build(folder, date, size, entry):
    """Why the period of `date` is not built: the report `entry` covers its bucket."""
    bounds = buckets(date, size, 0)[0]
    following = (bounds[1], _midnight(_shift(bounds[1].date(), size, 1)))
    return (f"the latest {size} complete by {date}, {bucket_name(bounds, size)}, is covered by the period of "
            f"{entry['date']}: nothing is built until the next {size} completes at the end of "
            f"{(following[1] - dt.timedelta(days=1)).date()}")


def cadence(study):
    """`report_every`, how often a report is written, which every period needs."""
    if study.get("kind") == "snapshot":
        raise Refused("a snapshot has no report cadence: `resume` names its next step")
    every = study.get("report_every")
    if every not in ("weekly", "monthly"):
        raise Refused("report_every is not set in study.json: ask the operator whether a report is written weekly or "
                      "monthly, write it, and run the command again")
    return every


def previous_cut(last, key, started):
    """The start of the last run of project `key` in the report `last`: a later report's runs
    start after it. `started` maps the project's ingested run ids to their start times."""
    return max((started[i] for i in last["runs"].get(key, []) if i in started),
               default=parse_time(last["period"]["to"]))


def _within(at, start=None, end=None, after=None):
    """Whether the time `at` falls in a period's window: from `start`, after `after`, before `end`."""
    return not ((start and at < start) or (end and at >= end) or (after and at <= after))


def select_runs(runs, start=None, end=None, after=None, floor=RUN_FLOOR):
    """The runs started in [start, end) and after `after`, by start time, and those left out
    under the judged floor, with the reason."""
    chosen, excluded = [], []
    for r in sorted(runs, key=lambda r: parse_time(r["started_at"])):
        if not _within(parse_time(r["started_at"]), start, end, after):
            continue
        share = r["judged"] / r["expected"] if r["expected"] else 0.0
        if share < floor:
            excluded.append({"run_id": r["run_id"],
                             "reason": f"{fmt_percent(share)} of expected answers judged "
                                       f"({r['judged']} of {r['expected']}), under the 90% floor"})
        else:
            chosen.append(r)
    return chosen, excluded


def health(runs, ended, versions, window, until=None):
    """What a project's period lacks. `completed`: its runs started in the `window`, those under the judged floor
    included. `ended`: the runs that ended with no results (`history/ended.json`) started in it. `weeks_without_run`:
    on a daily or weekly schedule, the latest version's, the ISO weeks overlapping the window in which no completed run
    of the project started. A week counts once it has ended by the window's end, or by `until`, the date the project
    was replaced, and only when it starts after the project is first known: its first run or version."""
    starts = [parse_time(r["started_at"]) for r in runs]
    placed = [(e, parse_time(e["started_at"])) for e in ended if e.get("started_at")]
    schedule = versions[-1]["settings"].get("schedule") if versions else None
    weeks = []
    if schedule in WEEKS_CHECKED:
        first = min(starts + [at for _, at in placed] + [parse_time(versions[0]["recorded_at"])])
        end = min(window["end"], until) if until else window["end"]
        ran = {at.astimezone(dt.timezone.utc).isocalendar()[:2] for at in starts}
        day = (window.get("start") or window["after"]).astimezone(dt.timezone.utc).date()
        week = dt.datetime.combine(day - dt.timedelta(days=day.weekday()), dt.time(), dt.timezone.utc)
        while week + dt.timedelta(days=7) <= end:
            if week >= first and week.isocalendar()[:2] not in ran:
                weeks.append("{}-W{:02d}".format(*week.isocalendar()[:2]))
            week += dt.timedelta(days=7)
    return {"completed": sum(1 for at in starts if _within(at, **window)),
            "ended": [{k: v for k, v in e.items() if k != "project"} for e, at in placed if _within(at, **window)],
            "weeks_without_run": weeks, "schedule": schedule}


def _health_line(key, h):
    n, weeks = h["completed"], h["weeks_without_run"]
    stopped = "; ".join(f"run {e['run_id']}, {e['status']}, started {e['started_at'][:10]}"
                        + (f": {e['error']}" if e.get("error") else "") for e in h["ended"])
    parts = [f"{n} completed run{'s' if n != 1 else ''}",
             f"{len(h['ended'])} ended with no results" + (f" ({stopped})" if stopped else "")]
    if h["schedule"] in WEEKS_CHECKED:
        parts.append(f"{len(weeks)} week{'s' if len(weeks) != 1 else ''} with no completed run"
                     + (f" ({', '.join(weeks)})" if weeks else "") + f" on a {h['schedule']} schedule")
    else:
        parts.append(f"weeks without a run not checked on a schedule of {h['schedule'] or 'none'}")
    return f"Health of {key}: " + ", ".join(parts) + " (tell the operator)."


def judged_under(run, question, first):
    """The version whose criteria a run's answers to `question` were judged under: the one its question was settled to
    (`criteria_settled`), else the run's, else `first`, the first recorded version, for a run that predates them all."""
    settled = (run.get("criteria_settled") or {}).get(question)
    if settled:
        return settled["version"]
    return run["version"] if run["version"] is not None else first


def latest_criteria(runs, versions):
    """A period that holds two versions of a question whose criteria changed uses the runs
    of the latest version only: the earlier runs lose that question. A run with no version
    was matched against the first recorded version and is read as judged under it; a run
    inside a detection window whose rubric is unknown loses the questions it lists in
    `criteria_unknown`. Returns the runs and {run id: questions dropped}."""
    if not runs:
        # A project with no run in the period, a snapshot never created included, which has no version either.
        return [], {}
    numbers = [r["version"] for r in runs if r["version"] is not None]
    hashes = {v["version"]: {q["key"]: q["criteria_hash"] for d in v["dimensions"] for q in d["questions"]}
              for v in versions}
    latest = hashes[max(numbers)] if numbers else {}
    first = versions[0]["version"]
    out, dropped = [], {}
    for r in runs:
        gone = {q for q in r["plan"]["questions"] if q in latest
                and hashes.get(judged_under(r, q, first), {}).get(q, latest[q]) != latest[q]}
        gone |= set(r.get("criteria_unknown") or ()) & set(r["plan"]["questions"])
        if gone:
            dropped[str(r["run_id"])] = sorted(gone)
            r = {**r, "plan": {**r["plan"], "questions": [q for q in r["plan"]["questions"] if q not in gone]},
                 "responses": [x for x in r["responses"] if x["question"] not in gone]}
        out.append(r)
    return out, dropped


# The addresses an answer's text cites: its links and bare addresses, and a numbered citation [n] read as its n-th source.
_INLINE = re.compile(r"(?:https?://|www\.)[^\s<>\[\]\"'()]+", re.I)
_NUMBERED = re.compile(r"\[(\d{1,3})\](?![(:])")


def _cited_inline(answer, sources):
    urls = [u.rstrip(".,;:!?*_") for u in _INLINE.findall(answer)]
    return urls + [sources[int(n) - 1].get("url") or "" for n in _NUMBERED.findall(answer) if 0 < int(n) <= len(sources)]


def _found(text, terms, domain=False):
    """How many times the terms stand in a folded text, each on word boundaries; a domain also counts inside a longer
    host (shop.example.com holds example.com)."""
    edge = r"[\w-]" if domain else r"\w"
    return sum(len(re.findall(rf"(?<!{edge}){re.escape(folded(t))}(?!{edge})", text)) for t in terms if folded(t))


def _listed(url, listings):
    """Whether an address holds one of the listings, the pages that list a namesake, ignoring case."""
    url = folded(url)
    return any(re.search(rf"(?<!\w){re.escape(folded(f))}(?![\w-])", url) for f in listings if folded(f))


def _of_namesake(url, domain, namesake):
    return bool(url or domain) and (is_owned(domain, namesake.get("domains") or [])
                                    or _listed(url, namesake.get("listings") or []))


class Reader:
    """Subject and foil lookup over answers, from the study as it stands now. A name counts in the answer's text as its
    reader reads it (`common.prose`); with `prose_only` false it counts anywhere in the answer, links included, as in the
    periods built before that rule, which carry no `names_counted_in`."""

    def __init__(self, study, prose_only=True):
        self.prose_only = prose_only
        subject = study.get("subject") or {}
        self.aliases = subject.get("aliases") or []
        self.owned = subject.get("owned_domains") or []
        self.places = subject.get("places") or []
        self.namesakes = [n for n in subject.get("namesakes") or [] if isinstance(n, dict) and n.get("label")]
        # The names a namesake shares with the subject (those its label holds) mark neither of them.
        shared = {a for a in self.aliases for n in self.namesakes if first_mention(folded(n["label"]), [a]) is not None}
        self.distinct = [a for a in self.aliases if a not in shared]
        # The subject's former names (subject.former), each one of its aliases.
        self.former = [a for a in subject.get("former") or [] if a in self.aliases]
        foils = study.get("foils") or []
        self.foils = [f.get("aliases") or [] for f in foils]
        self.foil_names = [(f.get("label") or f.get("id"), f.get("aliases") or []) for f in foils]
        # The names of the other parties of each one: a name inside a longer one of theirs counts for theirs (M56).
        self.subject_others = [a for aliases in self.foils for a in aliases]
        self.foil_others = [[*self.aliases, *(a for j, other in enumerate(self.foils) if j != i for a in other)]
                            for i in range(len(self.foils))]
        self.foil_domains = [(f.get("label") or f.get("id"), f["domains"]) for f in study.get("foils") or []
                             if isinstance(f.get("domains"), list) and f["domains"]]

    @classmethod
    def of(cls, study, period):
        """The reader that counted the names of `period`."""
        return cls(study, prose_only=period.get("names_counted_in") == NAMES_IN)

    def _text(self, answer):
        return folded(prose(answer) if self.prose_only else answer)

    def author(self, domain):
        """`owned`, a foil's label, or `third` (a third party), subdomains included."""
        if is_owned(domain, self.owned):
            return "owned"
        return next((label for label, domains in self.foil_domains if is_owned(domain, domains)), "third")

    def foils_named(self, answer):
        """The labels of the foils an answer names."""
        text = self._text(answer)
        return [label for (label, aliases), others in zip(self.foil_names, self.foil_others)
                if first_mention(text, aliases, others) is not None]

    def _aliases_in(self, text):
        """The aliases standing in a folded text, one per occurrence, the longest read first and none inside another."""
        spans, found = [], []
        for alias in sorted(self.aliases, key=lambda a: -len(folded(a))):
            for m in mentions(text, alias, self.subject_others):
                if not any(m.start() < end and start < m.end() for start, end in spans):
                    spans.append((m.start(), m.end()))
                    found.append(alias)
        return found

    def _alias_marks(self, text):
        """The distinctive aliases standing in a folded text."""
        return sum(alias in self.distinct for alias in self._aliases_in(text))

    def former_only(self, answer):
        """True when an answer names the subject by its former names alone."""
        if not self.former or not answer:
            return False
        names = set(self._aliases_in(self._text(answer)))
        return bool(names) and names <= set(self.former)

    def _sides(self, answer, sources):
        """The marks of each side in an answer's text and the addresses the text cites (§Namesakes): the subject's weight,
        how many of its marks are distinctive aliases, and [(weight, namesake)] for each namesake."""
        text, cited = folded(prose(answer)), _cited_inline(answer, sources)
        aliases = self._alias_marks(text)
        own = (_found(text, self.places) + aliases + _found(text, self.owned, domain=True)
               + sum(is_owned(domain_of(u), self.owned) for u in cited))
        weights = []
        for n in self.namesakes:
            terms = [*(n.get("places") or []), *(n.get("products") or []), *(n.get("listings") or [])]
            weights.append((_found(text, terms) + _found(text, n.get("domains") or [], domain=True)
                            + sum(_of_namesake(u, domain_of(u), n) for u in cited), n))
        return own, aliases, weights

    def mixed(self, answer, sources):
        """True when an answer names the subject by an alias no namesake's label holds and bears a mark of a namesake,
        each read as `namesake` reads it (DEVPLAN M51). A mixed answer is counted for neither side."""
        if not self.namesakes or not answer:
            return False
        _, aliases, weights = self._sides(answer, sources)
        return bool(aliases) and max(w for w, _ in weights) > 0

    def namesake(self, answer, sources):
        """The label of the namesake an answer to a question on the subject describes, or None when it is about the
        subject (ARCHITECTURE.md, §Namesakes). Each side weighs its marks in the answer's text and in the addresses the
        text cites: the subject its places, its distinctive aliases and its own sites; a namesake its places, products,
        listings and sites. The heavier namesake wins over a lighter subject; on a tie the cited pages decide, and the
        namesake needs more of its own pages among them than the subject has. An answer whose text bears no mark of a
        namesake stays with the subject, whatever it cites."""
        if not self.namesakes or not answer:
            return None
        own, _, weights = self._sides(answer, sources)
        best = max(w for w, _ in weights)
        if not best or best < own:
            return None
        pages = [(sum(_of_namesake(s.get("url") or "", s.get("domain") or "", n) for s in sources), n)
                 for w, n in weights if w == best]
        most, top = max(pages, key=lambda p: p[0])
        if best > own or most > sum(is_owned(s.get("domain") or "", self.owned) for s in sources):
            return top["label"]
        return None

    def namesake_sentence(self, answer, label, sources=()):
        """The first sentence of an answer's text holding a mark of the namesake `label`, in its words or in a numbered
        citation of one of its pages, else its first sentence."""
        n = next(x for x in self.namesakes if x["label"] == label)
        terms = [*(n.get("places") or []), *(n.get("products") or []), *(n.get("listings") or []), *(n.get("domains") or [])]
        sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", prose(answer)) if x.strip()]
        return next((x for x in sentences if _found(folded(x), terms)
                     or any(_of_namesake(u, domain_of(u), n) for u in _cited_inline(x, list(sources)))),
                    sentences[0] if sentences else "")

    def position(self, answer):
        """None when the subject is not named; else 1 + the foils named before it."""
        if answer is None:
            return None
        text = self._text(answer)
        at = first_mention(text, self.aliases, self.subject_others)
        if at is None:
            return None
        before = 0
        for aliases, others in zip(self.foils, self.foil_others):
            other = first_mention(text, aliases, others)
            if other is not None and other < at:
                before += 1
        return 1 + before


def cell(responses, expected, reader):
    judged = [r["score"] for r in responses if r["score"] is not None]
    given = [r for r in responses if r["answer"] is not None]
    positions = [p for p in (reader.position(r["answer"]) for r in given) if p is not None]
    pairs = defaultdict(list)
    for r in responses:
        if r["score"] is not None:
            pairs[(r["question"], r["model"])].append(r["score"])
    domains, citing, with_sources = Counter(), 0, 0
    for r in responses:
        found = {s["domain"] for s in r["sources"] if s["domain"]}
        domains.update(found)
        if found:
            with_sources += 1
            citing += any(is_owned(d, reader.owned) for d in found)
    coverage = len(judged) / expected if expected else None
    foils = Counter(label for r in given for label in reader.foils_named(r["answer"]))
    out = {
        "mean": mean(judged),
        "figure": coverage is not None and coverage >= FIGURE_FLOOR and bool(judged),
        "received": len(responses), "judged": len(judged), "expected": expected, "coverage": coverage,
        "bands": {"1-2": sum(s <= 2 for s in judged), "3": sum(s == 3 for s in judged),
                  "4-5": sum(s >= 4 for s in judged)},
        "presence": {"named": len(positions), "given": len(given),
                     "rate": len(positions) / len(given) if given else None,
                     "position": mean(positions)},
        "unstable_pairs": [{"question": q, "model": m} for (q, m), s in sorted(pairs.items())
                           if max(s) - min(s) >= 2],
        "domains": dict(sorted(domains.items(), key=lambda kv: (-kv[1], kv[0]))),
        "owned": {"citing": citing, "with_sources": with_sources},
        "readings": readings(responses),
        "authors": _authors(responses, reader),
        "foils": dict(sorted(foils.items(), key=lambda kv: (-kv[1], kv[0]))),
    }
    if reader.namesakes:
        out["namesakes"] = _namesake_cell(responses)
    if reader.former:
        out["former"] = _former_cell(given, reader)
    return out


def _former_cell(given, reader):
    """The answers naming the subject by a former name alone, and the pages they cite most, each once per answer."""
    old = [r for r in given if reader.former_only(r["answer"])]
    pages = Counter(p for r in old for p in {page_of(s) for s in r["sources"] if s.get("url") or s.get("domain")})
    return {"answers": len(old),
            "pages": [[p, n] for p, n in sorted(pages.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_SOURCES]]}


def _namesake_cell(responses):
    """The answers about a namesake among `responses` (marked by `_period`): given, judged, their bands and the judged
    ones by namesake. The cell's own figures still count them: the deck draws them apart."""
    about = [r for r in responses if r.get("namesake")]
    scores = [r["score"] for r in about if r["score"] is not None]
    labels = Counter(r["namesake"] for r in about if r["score"] is not None)
    return {"given": sum(r["answer"] is not None for r in about), "judged": len(scores),
            "bands": {"1-2": sum(s <= 2 for s in scores), "3": sum(s == 3 for s in scores), "4-5": sum(s >= 4 for s in scores)},
            "labels": dict(sorted(labels.items(), key=lambda kv: (-kv[1], kv[0])))}


def _authors(responses, reader):
    """Answers citing owned pages, a foil's pages, third-party pages and third-party pages only, out of those citing
    any; and the foil pages most cited, each counted once per answer."""
    counts, pages = Counter(), Counter()
    for r in responses:
        cited = [(s, reader.author(s["domain"])) for s in r["sources"] if s["domain"]]
        if not cited:
            continue
        counts["with_sources"] += 1
        kinds = {"owned" if a == "owned" else "third" if a == "third" else "foil" for _, a in cited}
        counts.update(kinds)
        counts["third_only"] += kinds == {"third"}
        pages.update({(page_of(s), a) for s, a in cited if a not in ("owned", "third")})
    return {"owned": counts["owned"], "foil": counts["foil"], "third": counts["third"], "third_only": counts["third_only"],
            "with_sources": counts["with_sources"],
            "foil_pages": [{"page": page, "foil": foil, "answers": n}
                           for (page, foil), n in sorted(pages.items(), key=lambda kv: (-kv[1], kv[0]))[:5]]}


def _domains(r):
    return {s["domain"] for s in r["sources"] if s["domain"]}


def _question_insights(scope, rs, runs, models, study_question, text, reader, lang):
    """Fact currency, the sources behind a fact or a score, presence by run on a question
    naming no brand, and the answers that found no evidence, added to a question's scope."""
    given = [r for r in rs if r["answer"] is not None]
    by_run = [(run, [r for r in rs if r["run"] == run["run_id"]]) for run in runs]
    by_run = [(run, mine) for run, mine in by_run if mine]
    # Each run is read against the facts that held on the day it started.
    question = study_question or {}
    day = {run["run_id"]: run_day(run) for run, _ in by_run}
    read = {d: fact_terms(question, d, lang) for d in set(day.values())}

    def terms(r):
        return read.get(day.get(r["run"]))
    groups = {}
    if any(read.values()):
        facts = [(f, [run["run_id"] for run, _ in by_run if holds(f, day[run["run_id"]])]) for f in held(question)]
        facts = [(f, ids) for f, ids in facts if ids]
        shown = fact_terms({"facts": [f for f, _ in facts]})
        scope["facts"] = {
            "terms": {k: shown[k] for k in ("current", "outdated")}, "total": fact_cell(rs, terms),
            "by_model": {m: fact_cell([r for r in rs if r["model"] == m], terms) for m in models},
            "runs": [{"run_id": run["run_id"], "date": run["started_at"][:10], "total": fact_cell(mine, terms),
                      "by_model": {m: fact_cell([r for r in mine if r["model"] == m], terms) for m in models}}
                     for run, mine in by_run]}
        if any(f.get(k) for f, _ in facts for k in READ):
            scope["facts"]["held"] = [{"fact": f.get("fact"), **{k: f[k] for k in READ if f.get(k)}, "runs": ids}
                                      for f, ids in facts]
        kinds = [(classify(r["answer"], terms(r)), r) for r in given if terms(r)]
        groups["outdated"] = [_domains(r) for k, r in kinds if k == "outdated_only"]
        groups["current"] = [_domains(r) for k, r in kinds if k in ("current_only", "both")]
    groups["low"] = [_domains(r) for r in given if r["score"] is not None and r["score"] <= 2]
    groups["high"] = [_domains(r) for r in given if r["score"] is not None and r["score"] >= 4]
    # A pair of groups is read for its contrast, so it is listed only when both groups have an
    # answer citing a source.
    sources = {}
    for pair in (("outdated", "current"), ("low", "high")):
        if all(any(groups.get(group, ())) for group in pair):
            for group in pair:
                sources[group] = top_sources(groups[group], groups[OPPOSITE[group]])
    if sources:
        scope["group_sources"] = sources
    if reader.position(text) is None:
        scope["presence_runs"] = []
        for run, mine in by_run:
            answered = [r for r in mine if r["answer"] is not None]
            named = sum(1 for r in answered if reader.position(r["answer"]) is not None)
            scope["presence_runs"].append({"run_id": run["run_id"], "date": run["started_at"][:10], "named": named,
                                           "given": len(answered),
                                           "rate": named / len(answered) if answered else None})
    missing = {}
    for m in models:
        mine = [r for r in given if r["model"] == m]
        flagged = [says_missing(r["answer"], lang) for r in mine]
        if any(flagged):
            missing[m] = {"answers": sum(flagged), "given": len(mine),
                          "judged": sum(1 for r in mine if r["score"] is not None),
                          "mean": mean([r["score"] for r in mine]),
                          "mean_without": mean([r["score"] for r, f in zip(mine, flagged) if not f])}
    if missing:
        scope["missing"] = missing


def _expected(runs, questions, model=None):
    total = 0
    for run in runs:
        plan = run["plan"]
        qs = sum(1 for q in plan["questions"] if q in questions)
        ms = len(plan["models"]) if model is None else int(model in plan["models"])
        total += qs * ms * plan["rounds"]
    return total


def _scope(responses, runs, questions, models, reader):
    rs = [r for r in responses if r["question"] in questions]
    return {"total": cell(rs, _expected(runs, questions), reader),
            "by_model": {m: cell([r for r in rs if r["model"] == m], _expected(runs, questions, m), reader)
                         for m in models}}


def _layout(versions, runs):
    """The version a project's runs are read under: their latest; the first for runs older than every version."""
    numbers = [r["version"] for r in runs if r["version"] is not None]
    return next((v for v in versions if v["version"] == max(numbers, default=0)), versions[0])


def _folds(study):
    """{replaced key: {by, date}} for each replacement recorded with `continue`: the projects whose runs are read as
    their successor's. How their questions are matched depends on the period (`_resolved`)."""
    keys = {p["key"] for p in study["projects"]}
    return {p["key"]: {"by": p["replaced"]["by"], "date": p["replaced"]["date"]} for p in study["projects"]
            if (p.get("replaced") or {}).get("series") == "continue" and p["replaced"]["by"] in keys}


def _matched(old, new):
    """How the questions of a replaced project's layout `old` are read as those of its successor's layout `new`, the
    layouts a period reads: a question is the successor's question worded the same (whitespace and case aside), and,
    where that text is asked more than once in either, the one under the topic of the same name. A question the
    topic does not settle stays unmatched (`ambiguous`), as does one the successor was not asked (`unmatched`).
    Topics are matched by name."""
    def asked(layout):
        return [(match_key(d["name"]), q["key"], match_key(q["text"]), q["text"])
                for d in layout["dimensions"] if not d["archived"] for q in d["questions"]]
    olds, news = asked(old), asked(new)
    texts = [Counter(t for _, _, t, _ in side) for side in (olds, news)]
    pairs = [Counter((n, t) for n, _, t, _ in side) for side in (olds, news)]
    questions, unmatched, ambiguous = {}, {}, {}
    for name, key, text, shown in olds:
        if not texts[1][text]:
            unmatched[key] = shown
        elif texts[0][text] == texts[1][text] == 1:
            questions[key] = next(k for _, k, t, _ in news if t == text)
        elif pairs[0][(name, text)] == pairs[1][(name, text)] == 1:
            questions[key] = next(k for n, k, t, _ in news if (n, t) == (name, text))
        else:
            ambiguous[key] = shown
    names = {}
    for d in (d for d in new["dimensions"] if not d["archived"]):
        names.setdefault(match_key(d["name"]), d["key"])
    return {"questions": questions, "unmatched": unmatched, "ambiguous": ambiguous,
            "dimensions": {d["key"]: names[match_key(d["name"])] for d in old["dimensions"]
                           if match_key(d["name"]) in names}}


def _crossed(runs, versions, layout, matched, written):
    """{question: {text, runs}}: the matched questions (`_matched`) a replaced project's `runs` answered under other
    criteria than the successor's in the `layout` the period reads, with the runs concerned. Their answers are left out
    of the period, as `latest_criteria` leaves out a project's own runs judged under earlier criteria. The criteria are
    those the versions record, each run's read with `judged_under`; `written`, those of the questions in study.json, for
    a version that records none."""
    hashes = {v["version"]: {q["key"]: q.get("criteria_hash") for d in v["dimensions"] for q in d["questions"]}
              for v in versions}
    first = versions[0]["version"]
    now = {q["key"]: q.get("criteria_hash") for d in layout["dimensions"] for q in d["questions"]}
    texts = {q["key"]: q["text"] for v in versions for d in v["dimensions"] for q in d["questions"]}
    out = {}
    for run in runs:
        for old, new in matched["questions"].items():
            if old in run["plan"]["questions"] and (hashes.get(judged_under(run, old, first), {}).get(old)
                                                    or written.get(old)) != (now.get(new) or written.get(new)):
                out.setdefault(old, {"text": texts.get(old, old), "runs": []})["runs"].append(run["run_id"])
    return out


def _resolved(folds, chosen, versions, study):
    """`folds` (`_folds`) with each replaced project's questions and topics matched for the period of `chosen`, against
    the layouts it reads (`_layout`), and the answers to a matched question judged under other criteria (`_crossed`)."""
    written = {q["key"]: criteria_hash(q.get("rubric"), q.get("instructions"))
               for p in study["projects"] for d in p["dimensions"] for q in d["questions"]}
    out = {}
    for k, f in folds.items():
        if not versions[k] or not versions[f["by"]]:
            continue
        layout = _layout(versions[f["by"]], chosen[f["by"]][0])
        out[k] = {**f, **_matched(_layout(versions[k], chosen[k][0]), layout)}
        out[k]["crossed"] = _crossed(chosen[k][0], versions[k], layout, out[k], written)
    return out


def _fold_run(run, renamed, key, crossed=None):
    """A run of project `key`, replaced, read as its successor's: each question matched to one of the successor's takes
    the successor's key (`renamed`), the others keep theirs. The questions `crossed` (`_crossed`) lists for the run
    are left out of it."""
    gone = {q for q, e in (crossed or {}).items() if run["run_id"] in e["runs"]}
    if gone:
        run = {**run, "plan": {**run["plan"], "questions": [q for q in run["plan"]["questions"] if q not in gone]},
               "responses": [r for r in run["responses"] if r["question"] not in gone]}

    def name(q):
        return renamed.get(q, q)
    return {**run, "folded_from": key,
            "plan": {**run["plan"], "questions": list(dict.fromkeys(name(q) for q in run["plan"]["questions"]))},
            "responses": [{**r, "question": name(r["question"])} for r in run["responses"]],
            "criteria_settled": {name(q): v for q, v in (run.get("criteria_settled") or {}).items()},
            "criteria_unknown": [name(q) for q in run.get("criteria_unknown") or ()]}


def _pooled(chosen, key, folds):
    """The kept runs of project `key` and, read as its own, those of the projects whose series it carries on, by start
    time."""
    carried = [k for k, f in folds.items() if f["by"] == key]
    if not carried:
        return chosen[key][0]
    runs = chosen[key][0] + [_fold_run(r, folds[k]["questions"], k, folds[k]["crossed"]) for k in carried
                             for r in chosen[k][0]]
    return sorted(runs, key=lambda r: parse_time(r["started_at"]))


def _merged(layout, earlier, fold):
    """The successor's layout with the questions only the replaced project asks: under the successor's dimension of the
    same name, or in a dimension of their own."""
    dims = [{**d, "questions": list(d["questions"])} for d in layout["dimensions"]]
    by_key = {d["key"]: d for d in dims}
    for d in (d for d in earlier["dimensions"] if not d["archived"]):
        alone = [q for q in d["questions"] if q["key"] not in fold["questions"]]
        if not alone:
            continue
        into = by_key.get(fold["dimensions"].get(d["key"]))
        if into is not None and not into["archived"]:
            into["questions"] += alone
        else:
            by_key[d["key"]] = {**d, "questions": alone}
            dims.append(by_key[d["key"]])
    return {**layout, "dimensions": dims}


def on_subject_of(dimensions, reader):
    """The keys of the questions whose text names the subject: only their answers can describe a namesake."""
    return {q["key"] for d in dimensions for q in d["questions"] if reader.position(q["text"])}


def _about(response, reader):
    """An answer to a question on the subject with what it is about: `mixed` when it bears marks of both the subject and
    a namesake, about no namesake then; else the `namesake` it describes, None for the subject."""
    if reader.mixed(response["answer"], response["sources"]):
        return {**response, "namesake": None, "mixed": True}
    return {**response, "namesake": reader.namesake(response["answer"], response["sources"])}


LOW, HIGH = (1, 2), (4, 5)


def _disagreements(responses, runs, fields, reader, lang):
    """The answers whose score their text contradicts, for the operator (DEVPLAN M51). `low_but_present`: scored 1 or 2,
    naming the subject, neither mixed nor about a namesake, and, on a question with a fact holding on its run's day,
    stating the current term and no outdated one outside a former phrase. `high_but_wrong`: scored 4 or 5, and stating
    only the outdated term outside a former phrase, or mixed. Each quotes the judge's report, null when Sentl sent
    none."""
    day = {run["run_id"]: run_day(run) for run in runs}
    out = []
    for r in responses:
        if r["score"] is None or r["answer"] is None:
            continue
        terms = fact_terms(fields.get(r["question"]) or {}, day.get(r["run"]), lang)
        stated = classify(r["answer"], terms) if terms else None
        if (r["score"] in LOW and not r.get("mixed") and not r.get("namesake")
                and reader.position(r["answer"]) is not None and (terms is None or stated == "current_only")):
            kind = "low_but_present"
        elif r["score"] in HIGH and (r.get("mixed") or stated == "outdated_only"):
            kind = "high_but_wrong"
        else:
            continue
        out.append({"run_id": r["run"], "response_id": r["response_id"], "model": r["model"], "question": r["question"],
                    "score": r["score"], "kind": kind, "judge_report": r.get("judge_report")})
    return out


def _period(study, date, chosen, reader, versions, folds=None, report=False):
    """A period's body from `chosen`: {project key: (runs, runs left out, questions dropped)}.
    Its dimensions and questions are those of its runs' latest version, named and worded as
    then (an edit made after its last run belongs to the next period), less any with no
    answer expected; a period of runs older than every version takes the first one. `folds`
    (`_folds`): the replaced projects whose runs are read as their successor's; their runs stay
    listed under their own key, and the successor's block holds them. With `report`, the period is the report's and lists
    the judge's disagreements."""
    folds = _resolved(folds or {}, chosen, versions, study)
    period = {"schema": "sentl-monitor/period@2", "date": date, "names_counted_in": NAMES_IN, "runs": {}, "excluded": {},
              "versions": {}, "starts": {}, "dropped": {}, "asked": {}, "settings": {}, "projects": {}}
    starts = []
    lang = (study.get("market") or {}).get("language")
    for proj in study["projects"]:
        key = proj["key"]
        carried = [k for k, f in folds.items() if f["by"] == key]
        fields = studied(study, key, [(k, folds[k]["questions"]) for k in carried])
        runs, excluded, dropped = chosen[key]
        if excluded:
            period["excluded"][key] = excluded
        if dropped:
            period["dropped"][key] = dropped
        if runs:
            period["runs"][key] = [r["run_id"] for r in runs]
            period["versions"][key] = [r["version"] for r in runs]
            period["starts"][key] = [r["started_at"] for r in runs]
            starts += period["starts"][key]
        if key in folds:
            continue
        own, runs = runs, _pooled(chosen, key, folds)
        if not runs:
            continue
        responses = [{**r, "run": run["run_id"]} for run in runs for r in run["responses"] if r["match"] != "unmatched"]
        models = sorted({m for run in runs for m in run["plan"]["models"]})
        numbers = [r["version"] for r in own if r["version"] is not None]
        layout = _layout(versions[key], own)
        for k in carried:
            if chosen[k][0]:
                layout = _merged(layout, _layout(versions[k], chosen[k][0]), folds[k])
        if reader.namesakes:
            # Only an answer to a question on the subject can describe a namesake in its place.
            on_subject = on_subject_of(layout["dimensions"], reader)
            responses = [_about(r, reader) if r["question"] in on_subject else r for r in responses]
            apart = [r for r in responses if r.get("mixed")]
            period.setdefault("mixed", {})[key] = {"count": len(apart), "answers": [
                {"run_id": r["run"], "response_id": r["response_id"], "model": r["model"], "question": r["question"],
                 "score": r["score"], "sources": [s["url"] for s in r["sources"] if s.get("url")]} for r in apart]}
        if report:
            period.setdefault("judge_disagreements", {})[key] = _disagreements(responses, runs, fields, reader, lang)
        block, asked = {"dimensions": {}}, []
        for d in (d for d in layout["dimensions"] if not d["archived"]):
            questions = [q for q in d["questions"] if _expected(runs, {q["key"]})]
            if not questions:
                continue
            qkeys = [q["key"] for q in questions]
            entry = _scope(responses, runs, set(qkeys), models, reader)
            entry["questions"] = {q: _scope(responses, runs, {q}, models, reader) for q in qkeys}
            for q in questions:
                mine = [r for r in responses if r["question"] == q["key"]]
                _question_insights(entry["questions"][q["key"]], mine, runs, models, fields.get(q["key"]), q["text"],
                                   reader, lang)
                if reader.namesakes:
                    entry["questions"][q["key"]]["namesake_answers"] = [
                        {"run_id": r["run"], "response_id": r["response_id"], "namesake": r["namesake"]}
                        for r in mine if r.get("namesake")]
            block["dimensions"][d["key"]] = entry
            asked.append({"key": d["key"], "name": d["name"],
                          "questions": [{"key": q["key"], "text": q["text"]} for q in questions]})
        period["asked"][key] = asked
        if numbers:
            rounds, schedule = layout["settings"]["rounds"], layout["settings"]["schedule"]
        else:
            rounds = max(r["plan"]["rounds"] for r in runs)
            schedule = _schedule_of([r["started_at"] for r in runs]) or layout["settings"].get("schedule")
        period["settings"][key] = {"models": models, "rounds": rounds, "schedule": schedule}
        all_q = {q for e in block["dimensions"].values() for q in e["questions"]}
        block.update(_scope(responses, runs, all_q, models, reader))
        # A project's figure is the mean of its dimension figures, as Sentl scores a run.
        block["total"]["mean"] = mean([e["total"]["mean"] for e in block["dimensions"].values()])
        for m in models:
            block["by_model"][m]["mean"] = mean([e["by_model"][m]["mean"] for e in block["dimensions"].values()])
        period["projects"][key] = block
    # Recorded wherever the successor is measured, the replaced project's runs in the period or not: its questions'
    # fields, facts included, are read with the successor's (`common.measured`).
    for k, f in folds.items():
        if f["by"] in period["projects"]:
            period.setdefault("continued", []).append({
                "project": k, "by": f["by"], "date": f["date"], "questions": f["questions"], "dimensions": f["dimensions"],
                "unmatched": f["unmatched"], "ambiguous": f["ambiguous"], "crossed": f["crossed"],
                "models": {"before": sorted({m for r in chosen[k][0] for m in r["plan"]["models"]}),
                           "after": sorted({m for r in chosen[f["by"]][0] for m in r["plan"]["models"]})}})
    if applied(study, date):
        period["replacements"] = applied(study, date)
    if starts:
        period["from"], period["to"] = min(starts, key=parse_time), max(starts, key=parse_time)
    if reader.namesakes:
        period["namesakes"] = reader.namesakes
    if reader.former:
        period["former"] = reader.former
    return period


def _schedule_of(starts):
    """How often runs started, from the median gap between the distinct days they started on
    (a manual run and a rerun on the same day are one day); None for a single day."""
    days = sorted({parse_time(s).date() for s in starts})
    gaps = sorted((b - a).days for a, b in zip(days, days[1:]))
    if not gaps:
        return None
    median = gaps[len(gaps) // 2]
    return "daily" if median < 1.5 else "weekly" if median < 10 else "monthly"


def _cell_rows(runs, asked, criteria, reader, terms, on_subject=frozenset()):
    """The cell table of a bucket's `runs`: one cell per exact model id, question and criteria (`criteria(run, q)`, the
    hash the answers were judged under), each with one row per run, the rounds of the run pooled: the answers given, the
    answers judged and their mean, the answers naming the subject, those scored 4 or 5, and, on a question with facts
    holding on the run's day (`terms(q, run)`), the answers stating a term and those stating a current one. Only the
    questions `asked` count. Every answer counts as the weighing assigns it, a mixed answer to a question naming the
    subject (`on_subject`) included, as in the period's own cells; in a study recording namesakes each row also counts
    its `mixed` answers, which no figure reads."""
    cells = {}
    for run in runs:
        groups = defaultdict(list)
        for r in run["responses"]:
            if r["match"] != "unmatched" and r["question"] in asked:
                groups[(r["model"], r["question"])].append(r)
        for (model, q), rs in groups.items():
            given = [r for r in rs if r["answer"] is not None]
            scores = [r["score"] for r in rs if r["score"] is not None]
            apart = sum(q in on_subject and bool(reader.mixed(r["answer"], r["sources"])) for r in rs)
            row = {"run": run["run_id"], "answers": len(given), "judged": len(scores), "mean": mean(scores),
                   "present": sum(reader.position(r["answer"]) is not None for r in rs if r["answer"] is not None),
                   "favourable": sum(r["score"] >= 4 for r in rs if r["score"] is not None)}
            if reader.namesakes:
                row["mixed"] = apart
            found = terms(q, run)
            if found:
                facts = fact_cell(rs, found)
                row.update(stating=facts["stating"], current=facts["current_only"] + facts["both"])
            cells.setdefault((model, q, criteria(run, q)), []).append(row)
    return [{"model": m, "question": q, "criteria": c, "runs": rows}
            for (m, q, c), rows in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2] or ""))]


def _cells_of(study, period, chosen, versions, folds, reader):
    """{project key: cell table (`_cell_rows`)} of the projects `period` measures, from the runs `chosen` for it, as
    `_period` reads them: a replaced project's runs under its successor's keys, each answer under the criteria its own
    project judged it with."""
    matched = _resolved(folds, chosen, versions, study)
    lang = (study.get("market") or {}).get("language")
    written = {q["key"]: criteria_hash(q.get("rubric"), q.get("instructions"))
               for p in study["projects"] for d in p["dimensions"] for q in d["questions"]}
    hashes = {k: {v["version"]: {q["key"]: q.get("criteria_hash") for d in v["dimensions"] for q in d["questions"]}
                  for v in vs} for k, vs in versions.items()}
    out = {}
    for key in period["projects"]:
        carried = [k for k, f in matched.items() if f["by"] == key]
        fields = studied(study, key, [(k, matched[k]["questions"]) for k in carried])
        asked = {q["key"] for d in period["asked"][key] for q in d["questions"]}
        back = {k: {new: old for old, new in matched[k]["questions"].items()} for k in carried}

        def criteria(run, q, key=key, back=back):
            own = run.get("folded_from") or key
            asked_as = back.get(own, {}).get(q, q)
            first = versions[own][0]["version"] if versions[own] else None
            return hashes[own].get(judged_under(run, q, first), {}).get(asked_as) or written.get(asked_as)
        read = {}

        def terms(q, run, fields=fields, read=read):
            at = (q, run_day(run))
            if at not in read:
                read[at] = fact_terms(fields.get(q) or {}, at[1], lang)
            return read[at]
        out[key] = _cell_rows(_pooled(chosen, key, matched), asked, criteria, reader, terms,
                              on_subject_of(period["asked"][key], reader) if reader.namesakes else frozenset())
    return out


def _value(rows, metric):
    """A cell's value over its runs, their answers pooled: the mean score, or the share of the answers given that name the
    subject (`presence`), of the answers judged scored 4 or 5 (`favourable`), of the answers stating a term that state a
    current one (`current`). None when the cell has no answer to count."""
    if metric == "mean":
        judged = sum(r["judged"] for r in rows if r["mean"] is not None)
        return round(sum(r["mean"] * r["judged"] for r in rows if r["mean"] is not None) / judged, 10) if judged else None
    part, whole = {"presence": ("present", "answers"), "favourable": ("favourable", "judged"),
                   "current": ("current", "stating")}[metric]
    total = sum(r.get(whole) or 0 for r in rows)
    return round(sum(r.get(part) or 0 for r in rows) / total, 10) if total else None


def _figures(cells, before, now):
    """Each bucket's figure on `cells`, with fixed weights: the mean over the cells of each cell's value, on the cells with
    a value in both buckets, and the change from the bucket before."""
    out = {}
    for metric in METRICS:
        pairs = [(b, n) for b, n in ((_value(before[c], metric), _value(now[c], metric)) for c in cells)
                 if b is not None and n is not None]
        if pairs:
            b, n = (round(sum(side) / len(pairs), 10) for side in zip(*pairs))
            out[metric] = {"before": b, "now": n, "delta": round(n - b, 10), "cells": len(pairs)}
    return out


NO_COMMON_CELL = ("No cell, an exact model id with a question and its criteria, has answers in both buckets: there is no "
                  "delta.")


def _record(bucket, before, now_cells, before_cells, asked):
    """A project's comparison of its bucket with the bucket before (DEVPLAN M47): both buckets with their cell tables,
    the cells both hold, and the figures on those cells at project, dimension and question level; with no common cell,
    a statement that there is none and no figure. `asked`: the period's dimensions, which place each question."""
    now = {(c["model"], c["question"], c["criteria"]): c["runs"] for c in now_cells}
    earlier = {(c["model"], c["question"], c["criteria"]): c["runs"] for c in before_cells}
    common = [c for c in now if c in earlier]
    out = {"bucket": {**bucket, "cells": now_cells}, "before": {**before, "cells": before_cells},
           "common": [{"model": m, "question": q, "criteria": h} for m, q, h in common]}
    if not common:
        return {**out, "figures": None, "statement": NO_COMMON_CELL}
    dimension = {q["key"]: d["key"] for d in asked for q in d["questions"]}
    out["figures"] = {
        "project": _figures(common, earlier, now),
        "dimensions": {d["key"]: _figures([c for c in common if dimension.get(c[1]) == d["key"]], earlier, now)
                       for d in asked if any(dimension.get(c[1]) == d["key"] for c in common)},
        "questions": {q: _figures([c for c in common if c[1] == q], earlier, now)
                      for q in dict.fromkeys(c[1] for c in common)}}
    return out


def vendor(model):
    """Who makes a model: the prefix of its id before the first "/", `openai` for `openai/gpt-5-nano`."""
    return model.split("/", 1)[0]


def _points(cells):
    """{vendor: {mean, answers, models}} of one bucket's cell table: the mean score of each vendor's judged answers, over
    every cell it answered in, how many answers that is, and the exact model ids that gave them."""
    found = {}
    for c in cells:
        rows = [r for r in c["runs"] if r["mean"] is not None and r["judged"]]
        if rows:
            p = found.setdefault(vendor(c["model"]), [0.0, 0, set()])
            p[0] += sum(r["mean"] * r["judged"] for r in rows)
            p[1] += sum(r["judged"] for r in rows)
            p[2].add(c["model"])
    return {v: {"mean": round(total / n, 10), "answers": n, "models": sorted(models)}
            for v, (total, n, models) in sorted(found.items())}


def _series(study, key, files, now, size, table, first):
    """A project's points over the buckets in history, up to the report's bucket `now`: one entry per bucket, `vendors`
    empty where the bucket has no completed run. The entries of the latest earlier period file that holds them are kept,
    and the buckets after it are read with `table`; with none, every bucket from `first`, the bucket of the study's
    earliest run. The buckets before the project's first point are left out."""
    entries, start = [], first
    for f in files:
        held = ((f.get("record") or {}).get(key) or {}).get("series")
        if held and (f.get("bucket") or {}).get("size") == size and key not in changed_since(study, f) \
                and parse_time(held[-1]["start"]) < now[0]:
            entries, start = list(held), parse_time(held[-1]["end"])
            break
    while start <= now[0]:
        bounds = (start, _midnight(_shift(start.date(), size, 1)))
        cells = table(bounds)[0]
        entries.append({"start": _stamp(bounds[0]), "end": _stamp(bounds[1]), "vendors": _points(cells.get(key, []))})
        start = bounds[1]
    while entries and not entries[0]["vendors"]:
        entries.pop(0)
    return entries


def before_cells(study, files, bounds, size, from_runs, held):
    """({project key: cell table}, {project key: {"period": date of the earlier period file of that bucket, None when
    there is none, "read": "runs" or "period file"}}) of the bucket `bounds`. A project's table is rebuilt by
    `from_runs(bounds)`, which reads the bucket's runs in history/runs under today's rules, whenever `held(key, run_id)`
    finds every run the earlier period file of that bucket lists for it (`files`, latest first), and when no file holds
    the bucket or the project's replacement was answered otherwise since that file was built. Only when some of those
    runs are missing, as after a slim pack, is the table read from the file's record, counted under the rules of the
    version that wrote it."""
    start = bucket_entry(bounds, size)["start"]
    found = next((f for f in files if "record" in f and (f.get("bucket") or {}).get("start") == start
                  and f["bucket"]["size"] == size), None)
    if found is None:
        return from_runs(bounds), {}
    stale = set(changed_since(study, found))
    listed = found.get("runs") or {}
    file_read = {k for k in found["record"] if k not in stale and not all(held(k, i) for i in listed.get(k, ()))}
    cells = {k: found["record"][k]["bucket"]["cells"] for k in file_read}
    if len(cells) < len(found["record"]):
        again = from_runs(bounds)
        cells.update({k: again.get(k, []) for k in found["record"] if k not in cells})
    return cells, {k: {"period": found["date"], "read": "period file" if k in file_read else "runs"}
                   for k in found["record"]}


def before_lines(sources):
    """The operator lines for the projects whose bucket before was read from a period file."""
    return [f"Bucket before of {k} read from the period file of {s['period']}: its counts follow the version that wrote it."
            for k, s in sorted(sources.items()) if s["read"] == "period file"]


def _mixed_in(cells):
    """The mixed answers a bucket's cell table counts; None when its rows were counted before mixed answers were set
    apart."""
    rows = [r for c in cells for r in c["runs"]]
    return None if any("mixed" not in r for r in rows) else sum(r["mixed"] for r in rows)


def _record_line(key, rec):
    """What the operator is told of a project's record: the two buckets, where the bucket before was read, and how many
    cells both hold."""
    def name(entry):
        return bucket_name((parse_time(entry["start"]), parse_time(entry["end"])), entry["size"])
    before = rec["before"]
    source = f"the period of {before['period']}" if before.get("read") == "period file" else "the runs in history/runs"
    head = f"Record of {key}: the {name(rec['bucket'])}, against the {name(before)} read from {source}."
    if not rec["common"]:
        return f"{head} {rec['statement']}"
    found = rec.get("headlines") or {}
    held = [("project", m, h) for m, h in (found.get("project") or {}).items()] + \
        [(f"dimension {d}", m, h) for d, hs in (found.get("dimensions") or {}).items() for m, h in hs.items()]
    if any(h["provisional"] for _, _, h in held):
        told = (f"Provisional: a bucket holds {labels.PROVISIONAL_RUNS} runs or fewer on those cells, so no headline is "
                "labelled.")
    else:
        scopes = {}
        for scope, metric, h in held:
            if h["label"] == labels.CHANGED:
                scopes.setdefault(scope, []).append(metric)
        told = ("Labelled changed: " + "; ".join(f"{scope} {', '.join(ms)}" for scope, ms in scopes.items()) + "."
                if scopes else "No headline is labelled changed.")
    return f"{head} {len(rec['common'])} cell(s) hold answers in both. {told}"


def _left_out(period, where):
    return [f"Left out of {k}{where}: run {e['run_id']}, {e['reason']} (tell the operator)."
            for k, ex in period["excluded"].items() for e in ex]


def build(root, date, models_file=None):
    reset()
    folder = Study(root)
    study = folder.study
    require_language(study)
    wrong = unreadable(study)
    if wrong:
        raise Refused("study.json holds facts a period cannot read:\n  " + "\n  ".join(wrong))
    snapshot = study.get("kind") == "snapshot"
    if not snapshot:
        cadence(study)
        size = bucket_size(study)
        done = reported(folder, date, size)
        if done:
            raise Refused(nothing_to_build(folder, date, size, done))
    reader = Reader(study)
    names = schema.models(models_file) if models_file else {}
    keys = [p["key"] for p in study["projects"]]
    versions = {k: folder.versions(k) for k in keys}
    # A run ingested before its results carried their rubric, or before the project read that dates the edit, is settled
    # again with what the inbox holds now.
    runs = {k: [resettle(folder, k, r, versions[k]) for r in folder.runs(k)] for k in keys}
    if not snapshot:
        _require_choice(study, root)
    folds = _folds(study)
    reports = [] if snapshot else [e for e in folder.reports() if e["date"] < date]
    # The period's bucket, then the REBUILT before it, which a first report rebuilds and the record's bucket before is one
    # of.
    bounds = None if snapshot else buckets(date, size)
    periods_dir = folder.path("history", "periods")

    def out_of(k, day):
        """A project replaced with `exclude`, or read as the successor of one, stays out of the periods from then on."""
        return left_out(study, k, day) or (k in folds and left_out(study, folds[k]["by"], day))

    def pick(window, day=date):
        out = {}
        for k in keys:
            if out_of(k, day):
                out[k] = ([], [], {})
                continue
            chosen, excluded = select_runs(runs[k], **window(k))
            if snapshot and not chosen:
                # A snapshot is read from its runs that meet the judged floor, and from all of them when none does.
                chosen, excluded = select_runs(runs[k], floor=0.0, **window(k))
            kept, dropped = latest_criteria(chosen, versions[k])
            out[k] = (kept, excluded, dropped)
        return out

    def last_day(stop):
        return (stop - dt.timedelta(days=1)).date().isoformat()

    if snapshot:
        # The runs of every snapshot in the folder are pooled: a snapshot run again by hand adds answers as rounds do.
        windows = {k: {} for k in keys}
        chosen = pick(windows.get)
        held = {k: len(chosen[k][0]) for k in keys if chosen[k][0]}
        if sum(held.values()) == 1 and len(keys) == 1:
            lines = ["Snapshot: the period is one run of the project, compared with nothing."]
        else:
            lines = [f"Snapshot: the period pools {sum(held.values())} runs "
                     f"({', '.join(f'{k} {n}' for k, n in held.items())}), compared with nothing."]
        lines += [f"Snapshot {k} is left out of the period and the deck: "
                  + ("no run of it is ingested" if versions[k] else "it is not created in Sentl") + " (tell the operator)."
                  for k in keys if k not in held]
    else:
        # A later period also starts after the last run of the period before it, which a period built before buckets,
        # or a snapshot followed by the study, may have read inside this bucket.
        windows = {k: {"start": bounds[0][0], "end": bounds[0][1]} for k in keys}
        for k in keys if reports else ():
            windows[k]["after"] = previous_cut(reports[-1], k, {r["run_id"]: parse_time(r["started_at"]) for r in runs[k]})
        chosen = pick(windows.get)
        lines = [("First period: " if not reports else "The period is ")
                 + f"the {bucket_name(bounds[0], size)}, the latest {size} complete by {date}."]
    current = _period(study, date, chosen, reader, versions, folds, report=True)
    if not current["runs"]:
        reasons = [f"{k}: run {e['run_id']} left out, {e['reason']}" for k, ex in current["excluded"].items() for e in ex]
        raise BelowFloor("no run in the period" + (":\n  " + "\n  ".join(reasons) if reasons else
                                                   ": ingest the completed runs started in it first"))
    lines += _left_out(current, "")
    if not snapshot:
        ended = folder.ended()
        current["health"] = {k: health(runs[k], [e for e in ended if e["project"] == k], versions[k], windows[k],
                                       parse_time(record(study, k)["date"]) if record(study, k) else None)
                             for k in keys if not out_of(k, date)}
        lines += [_health_line(k, h) for k, h in current["health"].items()]
    lines += [f"{k} is left out of the period: {record(study, k)['by']} replaced it on {record(study, k)['date']}, "
              "series exclude; its runs stay in history/." for k in keys if left_out(study, k, date)]
    built = [current]

    # Each period built here, with its bucket and the runs chosen for it: the record compares each with its bucket before.
    measured = [] if snapshot else [(bounds[0], current, chosen)]
    if not reports and not snapshot:
        # The periods before a first report are built again each time it is built, so none is left over. The runs of the
        # rebuilt periods must all be here, or they would be built again from fewer runs.
        folder.require_runs([load_json(p) for p in periods_dir.glob("*.json")
                             if p.stem < date and load_json(p).get("rebuilt")], date)
        for path in periods_dir.glob("*.json"):
            if path.stem < date and load_json(path).get("rebuilt"):
                path.unlink()
        for start, stop in bounds[1:]:
            day = last_day(stop)
            picked = pick(lambda k: {"start": start, "end": stop}, day)
            earlier = _period(study, day, picked, reader, versions, folds)
            lines += _left_out(earlier, f" (rebuilt period {day})")
            if earlier["runs"]:
                earlier.update(rebuilt=True, names={m: public_name(m, names)
                                                    for b in earlier["projects"].values() for m in b["by_model"]})
                measured.append(((start, stop), earlier, picked))
                built.append(earlier)
        rebuilt = sorted(p["date"] for _, p, _ in measured[1:])
        if rebuilt:
            lines.append(f"Rebuilt {len(rebuilt)} earlier period(s) from the project's runs, with no deck of their own: "
                         f"{', '.join(rebuilt)}. The first period compares with them (tell the operator).")
        else:
            lines.append(f"There is no earlier period: no completed run started before {bounds[0][0].date()} was "
                         "ingested.")

    if not snapshot:
        tables = {b[0]: (_cells_of(study, p, ch, versions, folds, reader),
                         {k: {"period": p["date"], "read": "runs"} for k in p["projects"]}) for b, p, ch in measured}
        earlier_files = [load_json(periods_dir / f"{d}.json") for d in sorted(
            {e["date"] for e in reports} | {p.stem for p in periods_dir.glob("*.json")
                                            if p.stem < date and load_json(p).get("rebuilt")}, reverse=True)
            if (periods_dir / f"{d}.json").is_file()]

        def from_runs(bounds_before):
            day = last_day(bounds_before[1])
            picked = pick(lambda k: {"start": bounds_before[0], "end": bounds_before[1]}, day)
            return _cells_of(study, _period(study, day, picked, reader, versions, folds), picked, versions, folds, reader)

        def table(bounds_before):
            if bounds_before[0] not in tables:
                tables[bounds_before[0]] = before_cells(study, earlier_files, bounds_before, size, from_runs,
                                                        folder.holds_run)
            return tables[bounds_before[0]]

        given = labels.margins(study)
        for b, one, _ in measured:
            before = (_midnight(_shift(b[0].date(), size, -1)), b[0])
            cells, sources = table(before)
            one["bucket"] = bucket_entry(b, size)
            if one is current:
                lines += before_lines({k: d for k, d in sources.items() if k in one["projects"]})
            one["record"] = {k: _record(one["bucket"], {**bucket_entry(before, size), **sources.get(k, {"period": None, "read": "runs"})},
                                        tables[b[0]][0][k], cells.get(k, []), one["asked"][k])
                             for k in one["projects"]}
            labels.label_records(one["record"], one["asked"], given)
            for k, found in (one.get("mixed") or {}).items():
                if k in one["record"]:
                    one["mixed"][k] = {"count": found["count"], "before": _mixed_in(one["record"][k]["before"]["cells"]),
                                       "answers": found["answers"]}
        # The chart of the report's period: each project's points over the buckets in history.
        started = [parse_time(r["started_at"]) for k in keys for r in runs[k] if r.get("started_at")]
        first = _midnight(_start_of(min(started).date(), size)) if started else bounds[0][0]
        for k in current["record"]:
            current["record"][k]["series"] = _series(study, k, earlier_files, bounds[0], size, table, first)
        for _, one, _ in measured[1:]:
            write_json(periods_dir / f"{one['date']}.json", one)

    lines += _continued(study, built)
    unavailable = folder.path("history", "unavailable.json")
    for e in (load_json(unavailable)["runs"] if unavailable.exists() else []):
        lines.append(f"Unavailable, left out until Sentl returns its results: run {e['run_id']} of {e['project']} "
                     f"({e['reason']}) (tell the operator).")
    for k, dropped in current["dropped"].items():
        kept = {q for r in chosen[k][0] for q in r["plan"]["questions"]}
        lost = sorted({q for qs in dropped.values() for q in qs} - kept)
        lines += [f"The criteria of {', '.join(shown)} changed in the period: run {run_id} of {k} is left out for them, "
                  "and the runs of the latest version are used (tell the operator)." for run_id, qs in dropped.items()
                  for shown in [[q for q in qs if q in kept]] if shown]
        text = {q["key"]: q["text"] for v in versions[k] for d in v["dimensions"] for q in d["questions"]}
        lines += [f"No run of {k} in the period is known to be judged under the latest criteria of {q} («{text.get(q, q)}»): "
                  "the question is left out of the period (tell the operator)." for q in lost]

    dates = {e["date"] for e in reports}
    dates |= {p.stem for p in periods_dir.glob("*.json") if p.stem < date and load_json(p).get("rebuilt")}
    # The period before: its answers open the episodes and its design and cited domains are set against this one's.
    prevs = [load_json(periods_dir / f"{d}.json") for d in sorted(dates, reverse=True)[:1]
             if (periods_dir / f"{d}.json").exists()]
    folder.require_runs(prevs, date)
    # A period built under another answer to a replacement holds another series for the projects concerned: their design
    # and cited domains are not set against it. The record reads that bucket again from its runs (`before_cells`).
    broken = [changed_since(study, p) for p in prevs]
    lines += [f"The design changes and cited domains of {k} are not set against the period of {p['date']}: that period "
              f"was built under another answer for {old} ({_answer(was)}; now {_answer(now)}) (tell the operator)."
              for p, found in zip(prevs, broken) for k, (old, was, now) in sorted(found.items())]
    prevs = [without(p, found) for p, found in zip(prevs, broken)]
    if prevs and prevs[0].get("names_counted_in") != NAMES_IN:
        lines.append(f"The period of {prevs[0]['date']} counted the names in the whole answer, links included, and this "
                     "one counts them in the answers' text, without link addresses: presence can differ by a few answers "
                     "for that alone (tell the operator).")
    cache = {(k, r["run_id"]): r for k in keys for r in runs[k]}
    # A run listed under a project that carries on another's series may be the other's: it is read from its own folder.
    owner = {r["run_id"]: k for k in keys for r in runs[k]}

    def run_of(key, run_id):
        key = owner.get(run_id, key)
        if (key, run_id) not in cache:
            cache[(key, run_id)] = folder.run(key, run_id)
        return cache[(key, run_id)]

    earlier = {k: _runs_of(prevs[0], k, run_of) if prevs and k not in broken[0] else [] for k in keys}
    matched = _resolved(folds, chosen, versions, study)
    now = {k: [(run, ()) for run in _pooled(chosen, k, matched)] for k in keys}
    current["previous"] = prevs[0]["date"] if prevs else None
    current.update(since_changes(study, current, prevs[0] if prevs else None, versions, reader.owned))
    # The insights the findings are written from read the whole period.
    _add_episodes(study, current, earlier, now, versions)
    current["presence_sources"] = _presence_sources(current, earlier, now, reader)
    seen = {m for p in [current, *prevs] for b in p["projects"].values() for m in b["by_model"]}
    for rec in (current.get("record") or {}).values():
        seen |= {c["model"] for side in ("bucket", "before") for c in rec[side]["cells"]}
        seen |= {m for e in rec.get("series") or () for v in e["vendors"].values() for m in v["models"]}
    current["names"] = _names(seen, names, prevs)
    write_json(periods_dir / f"{date}.json", current)

    material = [f"# Material for the period of {date}", ""]
    for proj in study["projects"]:
        kept = [] if proj["key"] in folds else _pooled(chosen, proj["key"], matched)
        if kept:
            responses = [{**r, "run": run["run_id"]} for run in kept for r in run["responses"] if r["match"] != "unmatched"]
            material += _material(proj, current["asked"][proj["key"]], current["projects"][proj["key"]],
                                  responses, kept, names, reader, study.get("report_language") or "en")
    material += _changes_material(study, current, versions, names)
    write_text(folder.path("history", "material", f"{date}.md"), "\n".join(material) + "\n")

    head = [f"Period {date}: " + "; ".join(f"{k} runs {v}" for k, v in current["runs"].items()) + "."]
    if current["previous"]:
        cited = current["cited"]
        lines.append(f"Since the period of {current['previous']}: {len(cited['new']) + len(cited['lost'])} domain(s) "
                     f"cited new or lost, {len(current['design_changes'])} design change(s).")
    for k, rec in (current.get("record") or {}).items():
        lines.append(_record_line(k, rec))
    for k in current["projects"]:
        if k in (current.get("mixed") or {}):
            lines.append(f"Mixed answers of {k}: {current['mixed'][k]['count']} (subject and namesake in the same answer).")
        lines.append(f"Judge disagreements of {k}: {len(current['judge_disagreements'][k])} (a low score where the subject "
                     "is named, a high score on an outdated fact or a mixed answer).")
    for k, block in current["projects"].items():
        for dkey, e in block["dimensions"].items():
            if not e["total"]["figure"]:
                t = e["total"]
                lines.append(f"Dimension {dkey} of {k}: {t['judged']} of {t['expected']} answers judged, "
                             "under 80%: shown without a figure (tell the operator).")
    return "\n".join(head + lines)


def _answer(answer):
    """A replacement's answer, (series, by), as `period` names it."""
    return f"{answer[0]}, by {answer[1]}" if answer else "no replacement"


def _carried(period, key):
    """The `continued` entries of the projects whose runs the period reads as `key`'s."""
    return [c for c in period.get("continued") or () if c["by"] == key]


def _pooled_ids(period, key):
    """The ids of the runs a period reads as project `key`'s: its own, and those of the projects it carries on."""
    return [i for k in [key, *(c["project"] for c in _carried(period, key))] for i in period["runs"].get(k, [])]


def _runs_of(period, key, run_of):
    """A period's runs of a project, each with the questions it lost in that period, and, read as its own, the runs of
    the projects whose series it carries on, by start time."""
    out = []
    for k, c in [(key, None), *((c["project"], c) for c in _carried(period, key))]:
        dropped = period.get("dropped", {}).get(k, {})
        for i in period["runs"].get(k, []):
            run, gone = run_of(k, i), tuple(dropped.get(str(i), ()))
            if c is not None:
                run = _fold_run(run, c["questions"], k, c.get("crossed"))
                gone = tuple(c["questions"].get(q, q) for q in gone)
            out.append((run, gone))
    if _carried(period, key):
        out.sort(key=lambda pair: parse_time(pair[0]["started_at"]))
    return out


def _continued(study, periods):
    """What `period` says of each replaced project whose runs the built `periods` read as its successor's."""
    found = {}
    for p in sorted(periods, key=lambda p: p["date"], reverse=True):
        for c in (c for c in p.get("continued") or () if p["runs"].get(c["project"])):
            entry = found.setdefault(c["project"], {"c": c, "days": [], "notes": {}})
            entry["days"].append(p["date"])
            for note in _notes(c):
                entry["notes"].setdefault(note, []).append(p["date"])
    lines = []
    for e in found.values():
        c = e["c"]
        lines.append(f"The runs of {c['project']} are read as {c['by']}'s in the period(s) of {', '.join(sorted(e['days']))}: "
                     f"{c['by']} replaced it on {c['date']}, series continue. {len(c['questions'])} question(s) worded "
                     "the same in both are one question each, their answers pooled; the questions only one of them asks "
                     "stay apart.")
        lines += [note.replace("{days}", ", ".join(sorted(days))) for note, days in e["notes"].items()]
    return lines


def _notes(c):
    """The lines of a period's `continued` entry `c` that depend on the period, with `{days}` for its dates."""
    old, by = c["project"], c["by"]
    notes = []
    if c.get("unmatched"):
        notes.append(f"In the period(s) of {{days}}, the questions of {old} that {by} does not ask stay rows of their "
                     f"own, with {old}'s answers only: {', '.join(f'«{t}»' for t in c['unmatched'].values())}.")
    notes += [f"«{t}» is asked under more than one topic, and the topic names do not tell which question of {by} it is: "
              f"in the period(s) of {{days}} {old}'s answers to it stay a row of their own (tell the operator)."
              for t in (c.get("ambiguous") or {}).values()]
    notes += [f"«{e['text']}» is judged under other criteria in {old} than in {by}: {old}'s answers to it are left out "
              "of the period(s) of {days} (tell the operator)." for e in (c.get("crossed") or {}).values()]
    return notes


def _require_choice(study, root):
    """Refuse a period while two projects ask mostly the same questions and the operator's answer for them is not
    recorded (`replace.unanswered`): pooled, they would count those questions twice. Their runs, dates and state in Sentl
    play no part, and a pair with no run in the period is asked about too."""
    pairs = unanswered(study)
    if pairs:
        raise Refused("\n".join(line for old, new in pairs for line in pair_question(study, old, new, root)))


def _answers_to(runs, question, models=None, about=None):
    """The answers to a question in `runs`, each with the `day` its run started (`facts.run_day`); with `about`, a
    question scope's `namesake_answers`, each answer about a namesake carries its label as `namesake`."""
    marked = {(a["run_id"], a["response_id"]): a["namesake"] for a in about or ()}
    return [{**r, "day": day, **({"namesake": marked[run["run_id"], r["response_id"]]}
                                 if (run["run_id"], r["response_id"]) in marked else {})}
            for run, gone in runs if question not in gone for day in [run_day(run)] for r in run["responses"]
            if r["question"] == question and r["match"] != "unmatched" and (models is None or r["model"] in models)]


def _add_episodes(study, period, earlier, now, versions):
    """Episodes of each question's mean and of its facts' current share, run by run, on the
    assistants every run of the series has, and leaving out the earlier runs judged under
    other criteria for the question. Each run's share is read against the facts that held on its day."""
    lang = (study.get("market") or {}).get("language")
    for proj in study["projects"]:
        key = proj["key"]
        block = period["projects"].get(key)
        if not block:
            continue
        fields = studied(study, key, [(c["project"], c["questions"]) for c in period.get("continued") or ()
                                      if c["by"] == key])
        hashes = {v["version"]: {q["key"]: q["criteria_hash"] for d in v["dimensions"] for q in d["questions"]}
                  for v in versions[key]}
        first = versions[key][0]["version"]
        latest = max((v for v in period["versions"].get(key, []) if v is not None), default=first)

        def criteria(run, q):
            return hashes.get(judged_under(run, q, first), {}).get(q)
        for dim in block["dimensions"].values():
            for q, scope in dim["questions"].items():
                question = fields.get(q) or {}
                now_hash = hashes.get(latest, {}).get(q)
                # A run of a replaced project carries that project's criteria, which this one's versions do not hold.
                before = [(run, gone) for run, gone in earlier[key]
                          if not run.get("folded_from") and criteria(run, q) == now_hash]
                series = before + now[key]
                models = set.intersection(*(set(run["plan"]["models"]) for run, _ in series)) if series else set()

                def values(runs):
                    out = []
                    for run, gone in runs:
                        rs = [] if q in gone else _answers_to([(run, ())], q, models)
                        terms = fact_terms(question, run_day(run), lang)
                        share = fact_cell(rs, terms)["current_share"] if terms else None
                        out.append((run["started_at"], (mean([r["score"] for r in rs]), share)))
                    return out
                past, current = values(before), values(now[key])
                found = [_dated({"measure": measure, **e}) for i, measure in enumerate(("mean", "current_share"))
                         for e in episodes([v[i] for _, v in past], [(d, v[i]) for d, v in current])]
                for e in (e for e in found if e["closed"]):
                    e["later"] = _later(e, [(d, v[0 if e["measure"] == "mean" else 1]) for d, v in current])
                if found:
                    scope["episodes"] = found


def _later(episode, series):
    """The runs after a closed episode whose value lies on its side of the range it was measured
    against: the close date is the first run back inside the range and says nothing about the runs
    after it."""
    lo, hi = episode["range"]
    end = parse_time(episode["last_at"])
    return [{"date": at[:10], "value": v} for at, v in series if v is not None and parse_time(at) > end
            and (v > hi + EPS if episode["side"] == "above" else v < lo - EPS)]


def _dated(episode):
    """An episode found on run start times: its dates as days, and the start times of its first
    and last run, which place it on either side of a split."""
    episode.update(first_at=episode["first"], last_at=episode["last"])
    for k in ("first", "last", "closed", "switched"):
        if episode.get(k):
            episode[k] = episode[k][:10]
    return episode


def _presence_sources(period, earlier, now, reader):
    """For a project whose presence the record labels changed, per question where the presence of a cell both buckets
    hold moved, the domains cited by the answers naming the subject in one period and by no answer to the question in
    the other."""
    out = []
    dimension = {(key, q["key"]): d["key"] for key, asked in period["asked"].items() for d in asked for q in d["questions"]}
    for key, rec in (period.get("record") or {}).items():
        presence = ((rec.get("headlines") or {}).get("project") or {}).get("presence") or {}
        if presence.get("label") != labels.CHANGED:
            continue
        # The questions where the presence of a cell both buckets hold moved, with the models of their common cells.
        moved_in = {c["question"] for c in (rec.get("screen") or {}).get("presence") or () if abs(c["effect"]) > EPS}
        shared = {}
        for c in rec["common"]:
            if c["question"] in moved_in:
                shared.setdefault(c["question"], set()).add(c["model"])
        for q, models in shared.items():
            dkey = dimension.get((key, q))
            this = [r for r in _answers_to(now[key], q, models) if r["answer"] is not None]
            last = [r for r in _answers_to(earlier[key], q, models) if r["answer"] is not None]

            def moved(here, there):
                cited = {d for r in there for d in _domains(r)}
                naming = Counter(d for r in here if reader.position(r["answer"]) is not None for d in _domains(r))
                return [{"domain": d, "answers": n} for d, n in sorted(naming.items(), key=lambda kv: (-kv[1], kv[0]))
                        if d not in cited][:TOP_SOURCES]
            new, lost = moved(this, last), moved(last, this)
            if new or lost:
                out.append({"project": key, "dimension": dkey, "question": q, "new": new, "lost": lost})
    return out


def _n_runs(n):
    return f"{n} run" + ("" if n == 1 else "s")


def _n_answers(n):
    return f"{n} answer" + ("" if n == 1 else "s")


def _share(n, m, answers=False):
    return f"{n} of " + (_n_answers(m) if answers else str(m)) + (f" ({fmt_percent(n / m)})" if m else "")


def _fact_line(c):
    s = c["stating"]
    return (f"answers stating a term {_share(s, c['given'])}; current only {_share(c['current_only'], s)}; "
            f"outdated only {_share(c['outdated_only'], s)}; both {_share(c['both'], s)}; "
            f"a current term {_share(c['current_only'] + c['both'], s)}")


def _fact_days(entry):
    start, end = entry.get("valid_from"), entry.get("valid_to")
    return f"from {start} to {end}" if start and end else f"from {start}" if start else f"to {end}" if end else "always"


GROUPS = {"outdated": "answers stating only an outdated term", "current": "answers stating a current term",
          "low": "answers scored 1-2", "high": "answers scored 4-5"}
OPPOSITE = {"outdated": "current", "current": "outdated", "low": "high", "high": "low"}


def _question_lines(scope, name, lang):
    """The insight sections of a question in the material, each only when it has content. A
    question without a figure has no mean to cite, so none is printed."""
    out = []
    figure = scope.get("total", {}).get("figure")
    facts = scope.get("facts")
    if facts and facts["total"]["stating"]:
        terms = facts["terms"]
        out += ["", "##### Fact currency", "",
                "Current terms: " + (", ".join(f"«{t}»" for t in terms["current"]) or "none")
                + "; outdated terms: " + (", ".join(f"«{t}»" for t in terms["outdated"]) or "none") + "."]
        if facts.get("held"):
            out.append("Facts read, each on the runs started on its days: " + "; ".join(
                f"«{h['fact']}» ({_fact_days(h)}) on {len(h['runs'])} run{'s' if len(h['runs']) != 1 else ''}"
                for h in facts["held"]) + ".")
        out.append(f"All assistants: {_fact_line(facts['total'])}")
        out += [f"- {name(m)}: {_fact_line(c)}" for m, c in facts["by_model"].items() if c["given"]]
        out.append("By run, all assistants then each:")

        def short(c):
            s = c["stating"]
            return (f"a current term {_share(c['current_only'] + c['both'], s)}, outdated only "
                    f"{_share(c['outdated_only'], s)}, both {_share(c['both'], s)}")
        for run in facts["runs"]:
            out.append(f"- {run['date']}: {short(run['total'])} | "
                       + " | ".join(f"{name(m)}: {short(c)}" for m, c in run["by_model"].items() if c["given"]))
    listed = scope.get("group_sources") or {}
    for title, pair in (("Sources behind the fact", ("outdated", "current")),
                        ("Sources behind the score", ("low", "high"))):
        if not any(group in listed for group in pair):
            continue
        out += ["", f"##### {title}", ""]
        for group in (g for g in pair if g in listed):
            entries = listed[group]
            out.append(f"Cited by most of the {GROUPS[group]} ({entries[0]['answers']} citing a source):")
            for e in entries:
                other = e["other"]
                out.append(f"- {e['domain']}: {_share(e['citing'], e['answers'])}; in the {GROUPS[OPPOSITE[group]]}: "
                           + _share(other["citing"], other["answers"]))
    if scope.get("presence_runs"):
        out += ["", "##### Presence by run", ""]
        out += [f"- {r['date']}: subject named in {_share(r['named'], r['given'], True)}"
                for r in scope["presence_runs"]]
    if scope.get("episodes"):
        out += ["", "##### Episodes", ""]
        for e in scope["episodes"]:
            mean_score = e["measure"] == "mean"
            shown = (lambda v: _fmt(v, lang)) if mean_score else fmt_percent
            label = "mean score" if mean_score else "share of the answers stating a current term"
            ending = (f"back inside on {e['closed']}" if e["closed"] else
                      f"jumped to the other side of the range on {e['switched']}" if e.get("switched") else
                      "still outside when the period ends")
            valued = not (mean_score and not figure)
            if valued:
                out.append(f"- {label}, {e['runs']} runs {e['side']} the range {shown(e['range'][0])} to "
                           f"{shown(e['range'][1])} of the {e['earlier']} runs before, from {e['first']} to "
                           f"{e['last']}: " + "; ".join(shown(v) for v in e["values"]) + f"; {ending}")
            else:
                out.append(f"- {label}, {e['runs']} runs {e['side']} the range of the {e['earlier']} runs before, "
                           f"from {e['first']} to {e['last']}; {ending}")
            if e.get("later"):
                out.append(f"  - still {e['side']} that range after the close: "
                           + "; ".join(x["date"] + (f" ({shown(x['value'])})" if valued else "") for x in e["later"])
                           + f"; the close date is the first run back inside the range; it says nothing about the "
                             f"runs after it, so do not write that the {label} was {e['side']} the range only during "
                             "the episode")
    if scope.get("missing"):
        out += ["", "##### Missing evidence", ""]
        out += [f"- {name(m)}: {_share(x['answers'], x['given'], True)} say no source of the kind asked for was "
                "found" + (f"; mean {_fmt(x['mean'], lang)} with them, {_fmt(x['mean_without'], lang)} without"
                           if figure else "")
                for m, x in scope["missing"].items()]
    return out


def _author_lines(authors, reader):
    """Who wrote the cited pages, on a dimension citing any, when the study lists its foils' domains."""
    if not authors["with_sources"] or not reader.foil_domains:
        return []
    n = authors["with_sources"]
    out = ["", "##### Who wrote the sources", "",
           f"Of the answers citing sources: owned pages in {_share(authors['owned'], n)}, a foil's pages in "
           f"{_share(authors['foil'], n)}, third-party pages in {_share(authors['third'], n)}."]
    if authors["foil_pages"]:
        out.append("Foil pages cited most: " + "; ".join(
            f"{p['page']} ({p['foil']}, {_n_answers(p['answers'])})"
            for p in authors["foil_pages"]))
    return out


def _foil_line(c):
    """The answers naming each competitor, as a table of the deck counts them."""
    given = c["presence"]["given"]
    return ["Competitors named: " + "; ".join(f"{label} in {n} of {_n_answers(given)}" for label, n in c["foils"].items())
            ] if c["foils"] else []


def _fmt(value, lang):
    """A figure as the report writes it and `check` reads it: one decimal, the report
    language's separator."""
    return "none" if value is None else fmt_decimal(value, lang)


def _cell_line(c, lang):
    p = c["presence"]
    rate = f" ({fmt_percent(p['rate'])})" if p["rate"] is not None else ""
    about = (c.get("namesakes") or {}).get("judged")
    namesakes = c["namesakes"]["bands"] if about else None
    return (f"mean {_fmt(c['mean'], lang)} | figure {'yes' if c['figure'] else 'no'} | judged {c['judged']} of "
            f"{c['expected']} | bands 1-2:{c['bands']['1-2']} 3:{c['bands']['3']} 4-5:{c['bands']['4-5']} | "
            + (f"of the judged, about a namesake {about} (1-2:{namesakes['1-2']} 3:{namesakes['3']} 4-5:{namesakes['4-5']}), "
               "which the deck draws apart from the rated answers | " if about else "")
            + f"subject named in {p['named']} of {_n_answers(p['given'])}{rate}, mean position {_fmt(p['position'], lang)}"
            + (f", resting on {c['readings']} readings of {_n_answers(p['given'])}" if c["readings"] < p["given"] else ""))


def _namesake_lines(reader):
    """The namesakes the period tells apart, with the marks it reads, for the writer."""
    if not reader.namesakes:
        return []
    out = ["Namesakes recorded: " + "; ".join(
        n["label"] + " (" + ", ".join(f"{kind} " + ", ".join(n[kind]) for kind in ("places", "products", "domains", "listings")
                                     if n.get(kind)) + ")" for n in reader.namesakes),
           "An answer to a question on the subject that describes one of them instead is marked «about a namesake»: the "
           "deck draws those answers as a part of their own, apart from the favourable, neutral and unfavourable ones."]
    return out


def _material(proj, dims, block, responses, runs, names, reader, lang):
    def name(model):
        info = names.get(model)
        return f"{info['name']} ({model})" if info else model

    out = [f"## Project {proj['name']}", "",
           "Each answer is between ~~~~ lines, exactly as Sentl returned it.",
           f"Runs: {', '.join(str(r['run_id']) for r in runs)}", *_namesake_lines(reader),
           f"Project: {_cell_line(block['total'], lang)}", ""]
    for m, c in block["by_model"].items():
        out.append(f"- {name(m)}: {_cell_line(c, lang)}")
    for d in dims:
        e = block["dimensions"][d["key"]]
        out += ["", f"### Dimension {d['name']}", "", f"Total: {_cell_line(e['total'], lang)}"]
        out += [f"- {name(m)}: {_cell_line(c, lang)}" for m, c in e["by_model"].items()]
        doms = e["total"]["domains"]
        out.append("Domains: " + (", ".join(f"{k} ({v})" for k, v in doms.items()) or "none"))
        out += _foil_line(e["total"])
        out += _author_lines(e["total"]["authors"], reader)
        if e["total"]["unstable_pairs"]:
            out.append("Unstable pairs: " + ", ".join(f"{u['question']} / {name(u['model'])}"
                                                      for u in e["total"]["unstable_pairs"]))
        for q in d["questions"]:
            names_subject = "yes" if reader.position(q["text"]) else "no"
            out += ["", f"#### Question: {q['text']}", f"names the subject: {names_subject}",
                    f"{_cell_line(e['questions'][q['key']]['total'], lang)}"]
            out += _foil_line(e["questions"][q["key"]]["total"])
            marked = {(a["run_id"], a["response_id"]): a["namesake"]
                      for a in e["questions"][q["key"]].get("namesake_answers") or []}
            if marked:
                labels = Counter(marked.values())
                out.append(f"answers about a namesake: {len(marked)} ("
                           + ", ".join(f"{label} {n}" for label, n in labels.most_common()) + ")")
            out += _question_lines(e["questions"][q["key"]], name, lang)
            for r in responses:
                if r["question"] != q["key"]:
                    continue
                score = "not judged" if r["score"] is None else f"score {r['score']}"
                about = marked.get((r.get("run"), r["response_id"]))
                score += f", about a namesake: {about}" if about else ""
                out += ["", f"**{name(r['model'])}**, {score}, sources: "
                        + (", ".join(s["domain"] for s in r["sources"]) or "none"), "",
                        "~~~~", r["answer"] if r["answer"] is not None else "(no answer)", "~~~~"]
    return out + [""]


# How the material names each metric of a headline.
HEADLINE_NAMES = {"mean": "mean rating", "presence": "presence", "favourable": "favourable share",
                  "current": "share stating a current term"}
# Of the screen, how many cells per metric the material lists.
SCREENED = 5


def _signed(value, lang, places):
    text = fmt_decimal(abs(value), lang, places)
    return ("+" if value > 0 else "-" if value < 0 else "") + text if text.strip("0,.") else text


def _headline_line(scope, metric, h, lang):
    """A headline as the material lists it: each bucket's mean of run values, the difference, its interval and the runs
    of each bucket, then the label; a provisional headline with no interval and no label."""
    if metric == "mean":
        a, b = fmt_decimal(h["before"], lang, 2), fmt_decimal(h["now"], lang, 2)
        diff, unit = _signed(h["effect"], lang, 2), ""
        low, high = (None, None) if h["low"] is None else (_signed(h["low"], lang, 2), _signed(h["high"], lang, 2))
    else:
        a, b = (fmt_decimal(v * 100, lang) + "%" for v in (h["before"], h["now"]))
        diff, unit = _signed(h["effect"] * 100, lang, 1), " points"
        low, high = (None, None) if h["low"] is None else (_signed(h["low"] * 100, lang, 1),
                                                          _signed(h["high"] * 100, lang, 1))
    runs = f"on {h['runs']['before']} and {h['runs']['now']} runs"
    head = f"- {scope} {HEADLINE_NAMES[metric]}: {a} before, {b} now, difference {diff}{unit}, "
    if h["provisional"]:
        return head + f"{runs}: provisional, {labels.PROVISIONAL_RUNS} runs or fewer, no label"
    return head + f"95% interval {low} to {high}{unit}, {runs}: {h['label']}"


def _screen_line(entry, metric, text, name, lang):
    """One cell of the screen: its question, its assistant, its difference and its run counts, with no label."""
    unit = "" if metric == "mean" else " points"
    scale = 1 if metric == "mean" else 100
    places = 2 if metric == "mean" else 1
    shown = f"difference {_signed(entry['effect'] * scale, lang, places)}{unit}"
    if entry["low"] is not None:
        shown += (f", 95% interval {_signed(entry['low'] * scale, lang, places)} to "
                  f"{_signed(entry['high'] * scale, lang, places)}{unit}")
    return (f"- {HEADLINE_NAMES[metric]}: «{text}», {name}: {shown}, on {entry['runs']['before']} and "
            f"{entry['runs']['now']} runs")


def episodes_behind(episodes, measure, delta, later_from):
    """The episodes of a measure that can explain a move of `delta`: on the side of the range
    the move goes to, and running in the later side of the comparison, which starts at the time
    `later_from` (an episode whose last run started before it belongs to the earlier side)."""
    side = "above" if delta > 0 else "below"
    start = parse_time(later_from)
    return [e for e in episodes or [] if e["measure"] == measure and e["side"] == side
            and parse_time(e["last_at"]) >= start]


def _episode_notes(scope, measure, text, delta, later_from):
    """The episodes of a question's measure in the whole period, beside a change they explain."""
    label = "mean score" if measure == "mean" else "share of the answers stating a current term"
    return [f"  - episode behind this change, «{text}»: {label} {e['side']} the range from {e['first']} to {e['last']}, "
            f"{e['runs']} runs; state its first date beside the change"
            for e in episodes_behind(scope.get("episodes"), measure, delta, later_from)]


def _names(seen, names, earlier):
    """The public name of each model seen: Sentl's list first; for a model it no longer lists, the name the latest earlier
    period recorded from that list, and only then a name made from the id."""
    out = {}
    for model in sorted(seen):
        made = public_name(model, {})
        kept = next((p["names"][model] for p in earlier if (p.get("names") or {}).get(model) not in (None, made)), None)
        out[model] = public_name(model, names) if (names.get(model) or {}).get("name") or not kept else kept
    return out


def _changes_material(study, period, versions, names):
    def name(model):
        return public_name(model, names)

    lang = study.get("report_language") or "en"
    out = ["## Changes since the bucket before", ""]
    records = period.get("record") or {}
    if not any(rec["before"]["cells"] for rec in records.values()):
        return out + ["There is no bucket before: this period is the first measurement.", ""]
    given = labels.margins(study)
    out += ["Each headline compares the mean of the runs' values in this bucket with the bucket before, on the answers "
            "both hold: the same model, question and rating criteria, each question and assistant weighing the same. "
            f"Its label: changed when the whole 95% interval lies beyond the margin ({fmt_decimal(given['mean'], lang)} "
            f"points on the mean rating, {fmt_decimal(given['share'] * 100, lang)} points on a share) and the "
            f"Benjamini-Hochberg test over the period's headlines holds it at {fmt_decimal(labels.FDR * 100, lang)}%; "
            "stable when the whole interval lies within the margin; cannot tell otherwise. A bucket of "
            f"{labels.PROVISIONAL_RUNS} runs or fewer is provisional: the difference with no interval and no label. Write "
            "that a figure rose or fell only for a headline labelled changed; give a stable one as held, and the others "
            "with both figures and no direction. Where an episode is listed beside a changed headline, state its first "
            "date in the same sentence.", ""]
    dims = {(key, d["key"]): d for key, asked in period["asked"].items() for d in asked}
    texts = {(key, q["key"]): q["text"] for (key, _), d in dims.items() for q in d["questions"]}
    for key, vs in versions.items():
        for d in (d for v in reversed(vs) for d in v["dimensions"]):
            dims.setdefault((key, d["key"]), d)
            texts.update({(key, q["key"]): q["text"] for q in d["questions"] if (key, q["key"]) not in texts})
    projects = {p["key"]: p["name"] for p in study["projects"]}

    def bucket(entry):
        return bucket_name((parse_time(entry["start"]), parse_time(entry["end"])), entry["size"])
    for key, rec in records.items():
        out += [f"### Project {projects.get(key, key)}: the {bucket(rec['bucket'])} against the {bucket(rec['before'])}", ""]
        if not rec["common"]:
            out += [rec["statement"], ""]
            continue
        models = sorted({c["model"] for c in rec["common"]})
        questions = list(dict.fromkeys(c["question"] for c in rec["common"]))
        out += [f"Compared on the answers of {', '.join(name(m) for m in models)} to "
                + "; ".join(f"«{texts.get((key, q), q)}»" for q in questions) + ".", ""]
        found = rec.get("headlines") or {}
        scopes = period["projects"].get(key, {}).get("dimensions", {})
        for metric, h in (found.get("project") or {}).items():
            out.append(_headline_line("project", metric, h, lang))
            if metric == "current" and h["label"] == labels.CHANGED:
                for dkey, scope in scopes.items():
                    for q in questions:
                        if q in scope.get("questions", {}):
                            out += _episode_notes(scope["questions"][q], "current_share", texts[(key, q)], h["effect"],
                                                  period["from"])
        for dkey, hs in (found.get("dimensions") or {}).items():
            for metric, h in hs.items():
                out.append(_headline_line(f"dimension {dims[(key, dkey)]['name']}", metric, h, lang))
                if h["label"] == labels.CHANGED:
                    for q in questions:
                        if q in scopes.get(dkey, {}).get("questions", {}):
                            out += _episode_notes(scopes[dkey]["questions"][q], "mean", texts[(key, q)], h["effect"],
                                                  period["from"])
        # The cells whose value moved, the largest first; a cell that held is not one of the largest differences.
        moved = [(metric, entry) for metric in labels.METRICS
                 for entry in [e for e in (rec.get("screen") or {}).get(metric) or () if abs(e["effect"]) > EPS][:SCREENED]]
        if moved:
            out += ["", "#### The largest differences, question by question and assistant by assistant", "",
                    "Ranked by size, with no label: cite one only as one of the largest differences.", ""]
            out += [_screen_line(entry, metric, texts.get((key, entry["question"]), entry["question"]),
                                 name(entry["model"]), lang) for metric, entry in moved]
        out.append("")
    previous = period.get("previous")
    if previous is None:
        return out
    shared_names = Counter(d["name"] for d in dims.values())

    def dim_name(key, dkey):
        """The dimension's name, with its project's when another project's dimension has the same name."""
        found = dims[(key, dkey)]["name"]
        return f"{found} ({projects.get(key, key)})" if shared_names[found] > 1 else found
    out += [f"### Domains cited since the period of {previous}", ""]
    for kind, label in (("new", "New"), ("lost", "Lost")):
        items = [f"{d['domain']} in {dim_name(d['project'], d['dimension'])} ({_n_answers(d['answers'])}"
                 + (" in the previous period" if kind == "lost" else "") + (", owned" if d["owned"] else "") + ")"
                 for d in period["cited"][kind]]
        out.append(f"{label}: " + ("; ".join(items) or "none"))
    if period.get("presence_sources"):
        out += ["", "### Sites behind a change of presence", ""]
        for entry in period["presence_sources"]:
            parts = []
            if entry["new"]:
                parts.append("cited by the answers naming the subject now and by no answer before: " + ", ".join(
                    f"{d['domain']} ({_n_answers(d['answers'])})" for d in entry["new"]))
            if entry["lost"]:
                parts.append("cited by the answers naming the subject before and by no answer now: " + ", ".join(
                    f"{d['domain']} ({_n_answers(d['answers'])} in the previous period)" for d in entry["lost"]))
            key = entry["project"]
            out.append(f"- «{texts[(key, entry['question'])]}» ({dim_name(key, entry['dimension'])}): " + "; ".join(parts))
    out += ["", f"### Design changes since the period of {previous}", ""]
    for d in period["design_changes"]:
        kind = d["change"].replace("_", " ")
        if d["change"] == "models":
            listed = {k: ", ".join(name(m) for m in d[k]) or "none" for k in ("added", "removed", "basis")}
            out.append(f"- models: added {listed['added']}; removed {listed['removed']}; "
                       f"in both {listed['basis']}")
        elif "name" in d:
            out.append(f"- {kind}: {d['name']}")
        else:
            out.append(f"- {kind}: «{d.get('text') or d['previous_text']}»"
                       + (f", earlier wording «{d['previous_text']}»" if d.get("text") and d.get("previous_text") else "")
                       + (f", from {d['since']}" if d.get("since") else ""))
    if not period["design_changes"]:
        out.append("None.")
    return out + [""]
