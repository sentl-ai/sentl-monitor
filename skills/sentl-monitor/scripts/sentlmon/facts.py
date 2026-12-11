"""Dated facts (DEVPLAN M50): which of a question's facts holds on a day, what `validate` refuses in them, and `fact`,
which records a fact's check against its source page. A fact holds from `valid_from` to `valid_to`, both days
included; a fact without them holds always."""

import datetime as dt

from .common import Refused, Study, iso_day, parse_time, today, write_json

DAYS = ("valid_from", "valid_to", "verified_at")
# The days a fact holds on decide how a period reads the answers; the others record its checks.
READ = ("valid_from", "valid_to")
EARLIEST, LATEST = "0000-01-01", "9999-12-31"


def holds(fact, day):
    """Whether `fact` holds on `day` (YYYY-MM-DD); every fact holds when no day is given."""
    if day is None:
        return True
    return (fact.get("valid_from") or day) <= day <= (fact.get("valid_to") or day)


def held(question, day=None):
    """The facts of `question` that hold on `day`, all of them when `day` is None."""
    return [f for f in question.get("facts") or () if isinstance(f, dict) and holds(f, day)]


def run_day(run):
    """The day a run started, in UTC, as the period's buckets count it; None for a run with no start time, which every
    fact holds for."""
    if not run.get("started_at"):
        return None
    return parse_time(run["started_at"]).astimezone(dt.timezone.utc).date().isoformat()


def _is_day(value):
    try:
        iso_day(value, "")
    except (Refused, TypeError):
        return False
    return True


def _span(fact):
    return fact.get("valid_from") or EARLIEST, fact.get("valid_to") or LATEST


def problems(facts, overlap=True, reading=False):
    """[(n, field, message)] of a question's `facts`: a day not written YYYY-MM-DD, `valid_from` after `valid_to`,
    `former` that is not a list of phrases, a conflict without its day, text or source, and, with `overlap`, two facts
    holding on one day. `reading`: only the fields that decide which fact a period reads and how (`valid_from`,
    `valid_to`, `former`)."""
    out, readable = [], []
    for n, f in enumerate(facts or ()):
        if not isinstance(f, dict):
            continue
        bad = [field for field in (READ if reading else DAYS) if f.get(field) is not None and not _is_day(f[field])]
        out += [(n, field, f"facts[{n}] {field} {f[field]!r} is not a date: write it YYYY-MM-DD") for field in bad]
        if any(field in READ for field in bad):
            continue
        start, end = f.get("valid_from"), f.get("valid_to")
        if start and end and start > end:
            out.append((n, "valid_from", f"facts[{n}] valid_from {start} is after valid_to {end}"))
            continue
        former = f.get("former")
        if former is not None and not (isinstance(former, list) and all(isinstance(p, str) and p.strip() for p in former)):
            out.append((n, "former", f"facts[{n}] former must be a list of phrases that mark the outdated term as past"))
        conflicts = f.get("conflicts")
        if not reading and conflicts is not None and not (isinstance(conflicts, list) and all(
                isinstance(c, dict) and _is_day(c.get("date")) and all(isinstance(c.get(k), str) and c[k].strip()
                                                                        for k in ("text", "source")) for c in conflicts)):
            out.append((n, "conflicts", f"facts[{n}] conflicts must each be {{date, text, source}}: the day written "
                                        "YYYY-MM-DD, what the page states and the page's address"))
        readable.append((n, f))
    if overlap:
        for i, (n, a) in enumerate(readable):
            for m, b in readable[i + 1:]:
                if max(_span(a)[0], _span(b)[0]) <= min(_span(a)[1], _span(b)[1]):
                    out.append((m, "valid_from", f"facts[{n}] and facts[{m}] hold on the same days: give each a "
                                                 "valid_from and a valid_to that do not overlap, or keep one fact"))
    return out


def unreadable(study):
    """The facts of `study` a period cannot read, each `<question key>: <problem>`."""
    return [f"{q.get('key')}: {message}" for p in study.get("projects") or () for d in p.get("dimensions") or ()
            for q in d.get("questions") or () for _, _, message in problems(q.get("facts"), overlap=False, reading=True)]


def _question(study, key):
    found = next((q for p in study.get("projects") or () for d in p.get("dimensions") or () for q in d.get("questions") or ()
                  if q.get("key") == key), None)
    if found is None:
        raise Refused(f"study.json has no question {key}")
    if not found.get("facts"):
        raise Refused(f"question {key} has no fact in study.json")
    wrong = problems(found["facts"], overlap=False, reading=True)
    if wrong:
        raise Refused(f"question {key}: " + "; ".join(message for _, _, message in wrong))
    return found


def _days(fact):
    start, end = fact.get("valid_from"), fact.get("valid_to")
    return f"from {start} to {end}" if start and end else f"from {start}" if start else f"to {end}" if end else "always"


def record(root, key, verified=None, conflict=None, source=None):
    """`fact`: on the fact of question `key` that holds on the day, record that its source page was read on `verified`
    and states it (`verified_at`), or what a page states against it (`conflict` and its `source`, appended to
    `conflicts` with today's date). The fact's text, terms and days are never changed: a page can be the outdated one."""
    if (verified is None) == (conflict is None):
        raise Refused("give --verified YYYY-MM-DD, or --conflict with --source")
    if verified is not None and source is not None:
        raise Refused("--source goes with --conflict: the address of the page that states otherwise")
    if conflict is not None and not conflict.strip():
        raise Refused("the conflict is empty: write what the page states against the fact")
    if conflict is not None and not (source or "").strip():
        raise Refused("--conflict needs --source, the address of the page that states it")
    day = iso_day(verified, "--verified") if verified is not None else today()
    folder = Study(root)
    study = folder.study
    question = _question(study, key)
    holding = held(question, day)
    if len(holding) != 1:
        spans = "; ".join(f"«{f.get('fact')}» {_days(f)}" for f in question["facts"] if isinstance(f, dict))
        raise Refused(f"{len(holding) or 'no'} facts of question {key} hold on {day}: {spans}")
    fact = holding[0]
    if verified is not None:
        fact["verified_at"] = day
        said = f"verified on {day} against its source"
    else:
        fact.setdefault("conflicts", []).append({"date": day, "text": conflict.strip(), "source": source.strip()})
        said = (f"conflict recorded on {day}: {conflict.strip()} ({source.strip()}); the fact is unchanged, and the "
                "operator decides whether to correct it")
    write_json(folder.path("study.json"), study)
    return f"{key}: «{fact.get('fact')}» {said}."
