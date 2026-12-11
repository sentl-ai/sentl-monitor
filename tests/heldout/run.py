#!/usr/bin/env python3
"""The held-out run (DEVPLAN M46): study folders kept outside the repository have their periods built again by the
current version at the dates of their reports, and a summary says, per study and date, what each period was compared
with and on which models, which changes it called, the health of each project, and what `period` printed or refused.
The operator reads it against the decks sent on those dates.

    python3 tests/heldout/run.py --studies <folder of study folders> --out <folder>

Each folder directly under --studies that holds study.json and sentl.json is copied into --out, and every command runs
on the copy: nothing is written under --studies. On a copy, `period` runs at each date of history/reports.json, in
order. Before the first date the copy's history/reports.json is emptied, and after each period that is built its entry
is recorded as `check` records it, with the status and deck of the original entry: each period then starts after the
runs of the period this run built before it, and compares with it. `period` reads the runs, versions and ended runs
through its own windows, so they are copied whole. The run calls neither Sentl nor the network. It writes
summary.json and summary.md into --out.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "sentl-monitor" / "scripts"
MONITOR = SCRIPTS / "monitor.py"
sys.path.insert(0, str(SCRIPTS))

from sentlmon.common import Study, load_json, write_json  # noqa: E402

KEPT = ("status", "deck", "file")
METRICS = ("mean", "presence", "current_share")


class Refused(Exception):
    pass


def study_folders(studies):
    return [p for p in sorted(studies.iterdir()) if p.is_dir() and (p / "study.json").is_file()
            and (p / "sentl.json").is_file()]


def _check_places(studies, out):
    if not studies.is_dir():
        raise Refused(f"{studies} is not a folder")
    if out == studies or studies in out.parents or out in studies.parents:
        raise Refused(f"--out {out} and --studies {studies} must not hold each other: the run writes only into --out")
    found = study_folders(studies)
    if not found:
        raise Refused(f"no folder under {studies} holds study.json and sentl.json")
    taken = [p.name for p in found if (out / p.name).exists()] + \
        [name for name in ("summary.json", "summary.md") if (out / name).exists()]
    if taken:
        raise Refused(f"{out} already holds {', '.join(taken)}: give an --out without them")
    return found


def _called(comparison):
    """The figures the comparison calls changed, project, dimension and question by question."""
    out = []

    def add(where, metrics):
        for kind in METRICS:
            m = metrics.get(kind) or {}
            if m.get("changed"):
                out.append({**where, "metric": kind, "now": m["now"], "previous": m["previous"], "delta": m["delta"]})
    for key, p in (comparison.get("projects") or {}).items():
        add({"project": key}, p)
    for key, dims in (comparison.get("dimensions") or {}).items():
        for dkey, e in dims.items():
            add({"project": key, "dimension": dkey}, e)
            for q, qe in (e.get("questions") or {}).items():
                add({"project": key, "dimension": dkey, "question": q}, qe)
    return out


def _basis(comparison):
    """Per project, the models both periods share and, per dimension, its status, the questions compared and those on a
    new baseline with the reason."""
    out = {}
    for key, dims in (comparison.get("dimensions") or {}).items():
        out[key] = {"models": sorted({m for e in dims.values() for m in e.get("models") or ()}),
                    "dimensions": {dkey: {"status": e["status"], "compared_questions": e.get("compared_questions") or [],
                                          "new_baseline": {q: qe.get("reason") for q, qe in (e.get("questions") or {}).items()
                                                           if qe.get("status") == "new_baseline"}}
                                   for dkey, e in dims.items()}}
    return out


def summarise(date, entry, proc, period):
    printed = proc.stdout.splitlines() + (proc.stderr.splitlines() if proc.returncode == 0 else [])
    out = {"date": date, "status": entry.get("status"), "exit": proc.returncode,
           "printed": [line for line in printed if line.strip()],
           "refused": proc.stderr.strip() or f"exit {proc.returncode}" if proc.returncode else None}
    if period is None:
        return out
    c = period.get("comparison") or {}
    out.update(
        runs={key: len(ids) for key, ids in period["runs"].items()}, compared_with=c.get("previous"),
        compared_rebuilt=(c.get("previous_period") or {}).get("rebuilt"), range_of=c.get("range_of") or [],
        bucket=period.get("bucket"), basis=_basis(c), called=_called(c),
        record={k: {"before": (r["before"] or {}).get("period"), "common": len(r["common"]),
                    "figures": (r["figures"] or {}).get("project")} for k, r in (period.get("record") or {}).items()},
        verdict_changes=[{k: v[k] for k in ("project", "dimension", "question", "model", "from", "to", "previous_mean",
                                            "mean")} for v in c.get("verdict_changes") or ()],
        domains=c.get("domains") or {"new": [], "lost": []}, design_changes=c.get("design_changes") or [],
        health=period.get("health") or {})
    return out


def rebuild(source, copy):
    """Copy `source` to `copy` and build its chain of periods there; the summary of each date."""
    shutil.copytree(source, copy, symlinks=False)
    folder = Study(copy)
    if folder.study.get("kind") == "snapshot":
        return {"skipped": "a snapshot folder has one period and no chain of reports", "dates": []}
    entries = folder.reports()
    write_json(folder.path("history", "reports.json"), [])
    dates = []
    for entry in entries:
        date = entry["date"]
        proc = subprocess.run([sys.executable, str(MONITOR), "period", "--study", str(copy), "--date", date],
                              capture_output=True, text=True)
        period = load_json(folder.path("history", "periods", f"{date}.json")) if proc.returncode == 0 else None
        if period is not None:
            folder.record_period(date, period, **{k: entry[k] for k in KEPT if k in entry})
        dates.append(summarise(date, entry, proc, period))
    return {"dates": dates}


def _line(c):
    where = " ".join(c[k] for k in ("project", "dimension", "question") if k in c)
    return f"{where} {c['metric']} {c['previous']:.3g} → {c['now']:.3g}"


def _design(x):
    if x["change"] == "models":
        return f"{x['project']} models added {', '.join(x['added']) or 'none'}, removed {', '.join(x['removed']) or 'none'}"
    return " ".join(str(x[k]) for k in ("project", "change", "question", "dimension") if x.get(k))


def markdown(summary):
    lines = ["# Held-out run", "", "Periods built again by the current version at the dates of each study's reports.", ""]
    for name, s in summary["studies"].items():
        lines += [f"## {name}", ""]
        if s.get("skipped"):
            lines += [f"Skipped: {s['skipped']}.", ""]
        for d in s["dates"]:
            lines.append(f"### {d['date']}" + (f" ({d['status']})" if d.get("status") else ""))
            lines.append("")
            if d["exit"]:
                lines += [f"- Refused, exit {d['exit']}: {' '.join(d['refused'].split())}", ""]
                continue
            against = d["compared_with"] or "nothing"
            lines.append(f"- Runs: {', '.join(f'{k} {n}' for k, n in d['runs'].items())}. Compared with: {against}"
                         + (" (rebuilt)" if d["compared_rebuilt"] else ""))
            if d.get("bucket"):
                lines.append(f"- Bucket: {d['bucket']['size']} from {d['bucket']['start'][:10]} to {d['bucket']['end'][:10]}")
            for key, r in (d.get("record") or {}).items():
                figures = "; ".join(f"{m} {f['before']:.3g} → {f['now']:.3g}" for m, f in (r["figures"] or {}).items())
                lines.append(f"- Record of {key}: {r['common']} common cell(s), bucket before read from "
                             f"{r['before'] or 'history/runs'}" + (f"; {figures}" if figures else ""))
            for key, b in d["basis"].items():
                dims = "; ".join(f"{dkey} {e['status']}" + (f", new baseline {', '.join(f'{q} ({r})' for q, r in e['new_baseline'].items())}"
                                                             if e["new_baseline"] else "") for dkey, e in b["dimensions"].items())
                lines.append(f"- Basis of {key}: {', '.join(b['models']) or 'no model'}; {dims}")
            lines.append("- Called: " + ("; ".join(_line(c) for c in d["called"]) or "none"))
            if d["verdict_changes"]:
                lines.append("- Verdicts: " + "; ".join(f"{v['project']} {v['question']} {v['model']} {v['from']} → {v['to']}"
                                                        for v in d["verdict_changes"]))
            if d["domains"]["new"] or d["domains"]["lost"]:
                lines.append("- Domains: " + "; ".join(f"{kind} {x['domain']} ({x['answers']})"
                                                      for kind in ("new", "lost") for x in d["domains"][kind]))
            if d["design_changes"]:
                lines.append("- Design changes: " + "; ".join(_design(x) for x in d["design_changes"]))
            for key, h in d["health"].items():
                ended = ", ".join(f"run {e['run_id']} {e['status']}" for e in h["ended"]) or "none"
                lines.append(f"- Health of {key}: {h['completed']} completed; ended with no results: {ended}; weeks without "
                             f"a run: {', '.join(h['weeks_without_run']) or 'none'}")
            lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build again the periods of study folders kept outside the repository, "
                                                 "on copies, and summarise them.")
    parser.add_argument("--studies", required=True, help="the folder whose subfolders are study folders; never written")
    parser.add_argument("--out", required=True, help="the folder for the copies and the summary")
    args = parser.parse_args(argv)
    studies, out = Path(args.studies).resolve(), Path(args.out).resolve()
    try:
        found = _check_places(studies, out)
    except Refused as exc:
        print(f"Refused: {exc}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    summary = {"schema": "sentl-monitor/heldout@1", "studies": {}}
    for source in found:
        try:
            summary["studies"][source.name] = rebuild(source, out / source.name)
        except (OSError, ValueError, KeyError) as exc:
            summary["studies"][source.name] = {"skipped": f"the copy could not be read ({type(exc).__name__}: {exc})",
                                               "dates": []}
        print(f"{source.name}: {len(summary['studies'][source.name]['dates'])} period(s) built")
    write_json(out / "summary.json", summary)
    (out / "summary.md").write_text(markdown(summary) + "\n", encoding="utf-8")
    print(f"Wrote {out / 'summary.json'} and {out / 'summary.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
