"""`replace`: a project replaced by another in Sentl, and the operator's choice for its series. `exclude`: the replaced
project leaves every period dated from the replacement on. `continue`: the successor carries on its series, and a period
reads the replaced project's runs as the successor's (ARCHITECTURE.md §Replaced projects). The skill never chooses:
`adopt` says when a project looks like a replacement, and `period` stops until the choice is recorded."""

from .common import Refused, Study, iso_day, match_key, now_iso, parse_time, today, write_json

SERIES = ("exclude", "continue")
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


def command(study_path, old, new):
    return f"monitor.py replace --study {study_path} --project {old} --by {new} --series exclude|continue"


def choice_lines(old, new):
    """What the operator chooses between, as `adopt` and `period` say it."""
    return [f"  exclude: {old} leaves every period dated from the replacement on; the series restarts on {new}, and "
            f"{old}'s last runs are left out.",
            f"  continue: {new} carries on {old}'s series; the same questions are pooled across the change of "
            "assistants, and the deck says which assistants changed and when."]


def adopt_hint(study, key, root):
    """The lines `adopt` prints when project `key` asks mostly the questions of a project already in the study."""
    entry = next(p for p in study["projects"] if p["key"] == key)
    lines = []
    for other in study["projects"]:
        if other["key"] == key or other.get("replaced") or not looks_replaced(other, entry):
            continue
        n, of = shared(other, entry)
        lines += [f"{key} looks like a replacement of {other['key']}: {n} of its {of} questions are worded as "
                  f"{other['key']}'s. If it replaces {other['key']}, the operator must choose:",
                  *choice_lines(other["key"], key),
                  f"Run `{command(root, other['key'], key)}` with the answer. Projects that run side by side, for "
                  "another audience or market, need nothing."]
    return lines


def handovers(study, runs):
    """(earlier, later) pairs of projects with no replacement recorded where `later` asks mostly `earlier`'s questions
    and every run of `earlier` started before the first run of `later`: the runs hand over, as when a project replaces
    another. Projects whose runs overlap run side by side. `runs` maps each key to its ingested runs."""
    starts = {k: [parse_time(r["started_at"]) for r in rs] for k, rs in runs.items()}
    out = []
    for a in study["projects"]:
        for b in study["projects"]:
            if a is b or a.get("replaced") or b.get("replaced") or not starts.get(a["key"]) or not starts.get(b["key"]):
                continue
            if max(starts[a["key"]]) < min(starts[b["key"]]) and looks_replaced(a, b):
                out.append((a["key"], b["key"]))
    return out


def replace(root, old, new, series, date=None):
    folder = Study(root)
    study, binding = folder.study, folder.binding
    if series not in SERIES:
        raise Refused(f"--series is {series!r}: choose exclude or continue")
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
    entry = next(p for p in study["projects"] if p["key"] == old)
    was = entry.get("replaced")
    entry["replaced"] = {"by": new, "date": date, "series": series, "recorded_at": now_iso()}
    binding["projects"][old]["replaced"] = {"by": new, "date": date, "series": series}
    write_json(folder.path("study.json"), study)
    write_json(folder.path("sentl.json"), binding)
    said = f"{old} is replaced by {new} from {date}, series {series}: {SERIES_TEXT[series]}."
    if was and (was["series"], was["by"], was["date"]) != (series, new, date):
        changed = [f"from {was[k]} to {v}" for k, v in (("series", series), ("by", new), ("date", date)) if was[k] != v]
        said += " The choice changed " + "; ".join(changed) + "."
    elif was:
        said += " The choice was already recorded."
    return said + (" Its runs and versions stay in history/. Build the period again (`period`) for any date it "
                   "changes, before its deck.")
