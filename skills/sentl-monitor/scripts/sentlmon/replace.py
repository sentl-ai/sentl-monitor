"""`replace`: a project replaced by another in Sentl, and the operator's choice for its series. `exclude`: the replaced
project leaves every period dated from the replacement on. `continue`: the successor carries on its series, and a period
reads the replaced project's runs as the successor's (ARCHITECTURE.md §Replaced projects). `apart`: the later project
replaces nothing, and both are separate series. The skill never chooses: two projects asking mostly the same questions
are a pair the operator answers for (`unanswered`), `adopt` asks at once, and `period` stops until the answer is
recorded, whatever the two projects' runs, dates or state in Sentl."""

from .common import Refused, Study, iso_day, match_key, now_iso, today, write_json

SERIES = ("exclude", "continue", "apart")
SERIES_TEXT = {"exclude": "the replaced project leaves every period dated from the replacement on",
               "continue": "the successor carries on the replaced project's series, its runs read as the successor's"}


def record(study, key):
    """The replacement recorded on project `key`, or None."""
    return next((p.get("replaced") for p in study.get("projects") or [] if p["key"] == key), None)


def left_out(study, key, date):
    """Whether project `key` stays out of the period dated `date`: it was replaced with `exclude` on that date or
    before."""
    found = record(study, key)
    return bool(found) and found["series"] == "exclude" and date >= found["date"]


def applied(study, date):
    """The replacements that shape the period dated `date`: {replaced key: {by, date, series}}. `continue` shapes every
    period built once it is recorded; `exclude` the periods dated from the replacement on."""
    return {p["key"]: {k: p["replaced"][k] for k in ("by", "date", "series")}
            for p in study.get("projects") or [] if p.get("replaced")
            and (p["replaced"]["series"] == "continue" or date >= p["replaced"]["date"])}


def changed_since(study, period):
    """{project key: (replaced key, answer then, answer now)} of the projects of a built `period` whose replacement the
    study now records with another answer for the period's date (`applied`), an answer being (series, by) or None. Built
    under another answer, the period holds another series for them, so it is not compared with them: the replaced
    project, and a successor where `continue` is the answer on either side, since only `continue` puts the replaced
    project's answers in the successor's block. None, `apart` and `exclude` leave that block as it was."""
    was = {k: (r["series"], r["by"]) for k, r in (period.get("replacements") or {}).items()}
    now = {k: (r["series"], r["by"]) for k, r in applied(study, period["date"]).items()}
    out = {}
    for old in sorted(was.keys() | now.keys()):
        if was.get(old) != now.get(old):
            for k in {old, *(a[1] for a in (was.get(old), now.get(old)) if a and a[0] == "continue")}:
                if k in (period.get("projects") or {}):
                    out[k] = (old, was.get(old), now.get(old))
    return out


def without(period, keys):
    """`period` with the blocks of projects `keys` left out, as read by a comparison that leaves them out."""
    return {**period, "projects": {k: b for k, b in period["projects"].items() if k not in keys},
            "asked": {k: a for k, a in (period.get("asked") or {}).items() if k not in keys}}


def _measured(proj):
    return [q for d in proj["dimensions"] if not d.get("archived") for q in d["questions"]]


def shared(earlier, later):
    """(how many of `later`'s measured questions `earlier` asks too, worded the same with whitespace and case aside, how
    many `later` measures)."""
    texts = {match_key(q["text"]) for q in _measured(earlier)}
    mine = _measured(later)
    return sum(match_key(q["text"]) in texts for q in mine), len(mine)


def looks_replaced(earlier, later):
    """Whether `later` asks mostly `earlier`'s questions: more than half of them."""
    n, of = shared(earlier, later)
    return bool(of) and 2 * n > of


def apart(study, a, b):
    """Whether the operator answered that projects `a` and `b` are separate series (`--series apart`)."""
    projects = {p["key"]: p for p in study.get("projects") or []}
    return b in (projects.get(a) or {}).get("apart", ()) or a in (projects.get(b) or {}).get("apart", ())


def unanswered(study):
    """[(earlier, later)]: the pairs of projects, in the order `study.json` lists them, where one asks mostly the
    other's questions (`looks_replaced`, either way) and no answer is recorded for the two, in either direction: neither
    is replaced, by the other or by a third project, and they are not `apart`. Their runs, dates and state in Sentl play
    no part."""
    projects = [p for p in study.get("projects") or [] if not p.get("replaced")]
    return [(a["key"], b["key"]) for i, a in enumerate(projects) for b in projects[i + 1:]
            if (looks_replaced(a, b) or looks_replaced(b, a)) and not apart(study, a["key"], b["key"])]


def worded(study, old, new):
    """How many questions of the pair (`old`, `new`) are worded the same, said of the project that asks mostly the
    other's."""
    projects = {p["key"]: p for p in study["projects"]}
    n, of = shared(projects[old], projects[new])
    if 2 * n > of:
        return f"{n} of its {of} questions are worded as {old}'s"
    n, of = shared(projects[new], projects[old])
    return f"{n} of {old}'s {of} questions are worded as {new}'s"


def command(study_path, old, new):
    return f"monitor.py replace --study {study_path} --project {old} --by {new} --series exclude|continue|apart"


def choice_lines(old, new):
    """The three answers the operator chooses from, as `adopt` and `period` say them."""
    return [f"  exclude: {old} leaves every period dated from the replacement on; the series restarts on {new}, and "
            f"{old}'s last runs are left out.",
            f"  continue: {new} carries on {old}'s series; the same questions are pooled across the change of "
            "assistants, and the deck says which assistants changed and when.",
            f"  apart: {new} does not replace {old}; both are separate series, as for another audience or market, "
            "and period stops asking about them."]


def pair_question(study, old, new, root):
    """What `adopt` and `period` say of an unanswered pair: the questions worded the same, the three answers and the
    command. `old` is the project `study.json` lists first; the operator may say the other is the older."""
    return [f"{new} looks like a replacement of {old}: {worded(study, old, new)}, and no answer is recorded for the "
            "two. A period pooling both would count those questions twice. Ask the operator which of three answers "
            "applies:",
            *choice_lines(old, new),
            f"Run `{command(root, old, new)}` with the answer, the two keys swapped if {new} is the older project. "
            "Until it is recorded, `period` stops."]


def adopt_hint(study, key, root):
    """The lines `adopt` prints for each project of the study that project `key` forms an unanswered pair with."""
    return [line for old, new in unanswered(study) if key in (old, new)
            for line in pair_question(study, old, new, root)]


def _set_apart(study, a, b, on):
    """Record, or take back, the operator's answer that projects `a` and `b` are separate series."""
    for x, y in ((a, b), (b, a)):
        entry = next(p for p in study["projects"] if p["key"] == x)
        keys = sorted(set(entry.get("apart") or ()) - {y} | ({y} if on and x == a else set()))
        if keys:
            entry["apart"] = keys
        else:
            entry.pop("apart", None)


def replace(root, old, new, series, date=None):
    folder = Study(root)
    study, binding = folder.study, folder.binding
    if series not in SERIES:
        raise Refused(f"--series is {series!r}: choose exclude, continue or apart")
    if study.get("kind") == "snapshot":
        raise Refused("a snapshot has no series to carry on or to leave")
    if old == new:
        raise Refused("a project cannot replace itself")
    folder.project(old)
    folder.project(new)
    for key in (old, new):
        if key not in binding["projects"]:
            raise Refused(f"{key} is in study.json but not in sentl.json: it is not set up in Sentl yet, and a "
                          "replacement is recorded between two projects that run in Sentl; run setup first")
    entry = next(p for p in study["projects"] if p["key"] == old)
    was = entry.get("replaced") if (entry.get("replaced") or {}).get("by") == new else None
    was_apart = apart(study, old, new)
    if series == "apart":
        if was:
            entry.pop("replaced")
            binding["projects"][old].pop("replaced", None)
        _set_apart(study, old, new, True)
        write_json(folder.path("study.json"), study)
        write_json(folder.path("sentl.json"), binding)
        said = f"{new} does not replace {old}: both are separate series, and period no longer asks about them."
        if was:
            said += f" The choice changed from {was['series']} to apart: build again (`period`) every period it shaped."
        elif was_apart:
            said += " The answer was already recorded."
        return said
    date = iso_day(date, "--date") if date is not None else today()
    if record(study, new):
        raise Refused(f"{new} is itself replaced by {record(study, new)['by']}: a replaced project cannot carry on "
                      "another's series")
    carried = [p["key"] for p in study["projects"] if (p.get("replaced") or {}).get("by") == old
               and p["replaced"]["series"] == "continue"]
    if carried and series == "continue":
        raise Refused(f"{old} carries on the series of {', '.join(carried)}: a series is carried over one change only; "
                      f"choose exclude, or record {', '.join(carried)} with exclude first")
    into = [p["key"] for p in study["projects"] if p["key"] != old and (p.get("replaced") or {}).get("by") == new
            and p["replaced"]["series"] == "continue"]
    if into and series == "continue":
        raise Refused(f"{', '.join(into)} already carries its series on into {new}: two series carried on into one "
                      "project would draw a question and a topic twice. Choose exclude for "
                      f"{old}, or record {', '.join(into)} with exclude first")
    was = entry.get("replaced")
    _set_apart(study, old, new, False)
    entry["replaced"] = {"by": new, "date": date, "series": series, "recorded_at": now_iso()}
    binding["projects"][old]["replaced"] = {"by": new, "date": date, "series": series}
    write_json(folder.path("study.json"), study)
    write_json(folder.path("sentl.json"), binding)
    said = f"{old} is replaced by {new} from {date}, series {series}: {SERIES_TEXT[series]}."
    if was_apart:
        said += f" The choice changed from apart to {series}."
    elif was and (was["series"], was["by"], was["date"]) != (series, new, date):
        changed = [f"from {was[k]} to {v}" for k, v in (("series", series), ("by", new), ("date", date)) if was[k] != v]
        said += " The choice changed " + "; ".join(changed) + "."
    elif was:
        said += " The choice was already recorded."
    return said + (" Its runs and versions stay in history/. Build the period again (`period`) for any date it "
                   "changes, before its deck.")
