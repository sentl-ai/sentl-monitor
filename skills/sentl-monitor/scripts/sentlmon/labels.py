"""The labels of a change between a bucket and the bucket before (ARCHITECTURE.md §What counts as a change).

The unit is the run. A run's value of a metric is taken over the record's common cells, each cell weighing the same, with
the rounds of the run averaged within each cell. The difference between the two buckets' means of run values gets a
Welch 95% interval, and a headline is labelled against the study's margin for its metric: `changed` when the whole
interval lies beyond the margin, `stable` when it lies within it, `cannot tell` otherwise. `changed` also needs the
Benjamini–Hochberg test over the headlines of one period. A bucket of `PROVISIONAL_RUNS` runs or fewer gives the
difference with no interval and no label. Standard library only: the t quantiles come from a table, the t distribution
from a regularized incomplete beta."""

import math
from collections import defaultdict

from .common import Refused

CHANGED, STABLE, CANNOT_TELL = "changed", "stable", "cannot tell"
# A bucket with this many runs or fewer on the common cells is provisional.
PROVISIONAL_RUNS = 3
# The margin of each kind of metric when study.json sets none: points on a mean of 1 to 5, a fraction on a share.
MARGINS = {"mean": 0.3, "share": 0.10}
# The false discovery rate of the Benjamini–Hochberg test over a period's headlines.
FDR = 0.10
# The metrics of a headline, as `record` computes them per cell.
METRICS = ("mean", "presence", "favourable", "current")
# The parts and wholes of a share in a cell table row.
SHARES = {"presence": ("present", "answers"), "favourable": ("favourable", "judged"), "current": ("current", "stating")}
# Two-sided 95% quantiles of Student's t, by degrees of freedom.
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
       21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
       40: 2.021, 60: 2.000, 120: 1.980, math.inf: 1.960}
PLACES = 10


def _r(value):
    return None if value is None else round(value, PLACES)


# --- margins ------------------------------------------------------------------

def margin_problems(study):
    """What is wrong with study.json `margins`: each value a positive number, under `mean` or `share`."""
    given = study.get("margins")
    if given is None:
        return []
    if not isinstance(given, dict):
        return [f"margins is {given!r}: write {{\"mean\": {MARGINS['mean']}, \"share\": {MARGINS['share']}}}, or leave "
                "it out for those values"]
    out = []
    for key, value in given.items():
        if key not in MARGINS:
            out.append(f"margins.{key} is not a margin: write mean (points on a rating of 1 to 5) or share (a fraction)")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0:
            out.append(f"margins.{key} is {value!r}: write a positive number")
    return out


def margins(study):
    """The study's margins, the defaults where study.json sets none; a misshapen value is refused."""
    problems = margin_problems(study)
    if problems:
        raise Refused("study.json: " + "; ".join(problems))
    return {**MARGINS, **(study.get("margins") or {})}


def margin_of(metric, given):
    return given["mean" if metric == "mean" else "share"]


# --- the t distribution -------------------------------------------------------

def t95(df):
    """The two-sided 95% quantile of t at `df` degrees of freedom, from `T95`, interpolated linearly in 1/df."""
    df = max(float(df), 1.0)
    if df in T95:
        return T95[df]
    points = sorted(T95)
    upper = next(p for p in points if p > df)
    lower = points[points.index(upper) - 1]
    x, xa, xb = 1 / df, 1 / lower, 0.0 if upper == math.inf else 1 / upper
    return T95[lower] + (T95[upper] - T95[lower]) * (x - xa) / (xb - xa)


def _continued_fraction(a, b, x):
    """The continued fraction of the incomplete beta function (modified Lentz)."""
    tiny, qab, qap, qam = 1e-300, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 3e-15:
            break
    return h


def betainc(a, b, x):
    """The regularized incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _continued_fraction(a, b, x) / a
    return 1 - front * _continued_fraction(b, a, 1 - x) / b


def t_pvalue(t, df):
    """The two-sided p-value of a t statistic at `df` degrees of freedom: P(|T| >= |t|)."""
    return betainc(df / 2, 0.5, df / (df + t * t))


# --- the interval and the label -------------------------------------------------

def welch(before, now):
    """(effect, low, high, p) of mean(now) − mean(before): the Welch 95% interval, with Welch–Satterthwaite degrees of
    freedom, and the p-value of "the difference is 0". Each side needs two values or more. With no variance on either
    side the interval is the effect itself."""
    n1, n2 = len(before), len(now)
    m1, m2 = sum(before) / n1, sum(now) / n2
    a = sum((x - m1) ** 2 for x in before) / (n1 - 1) / n1
    b = sum((x - m2) ** 2 for x in now) / (n2 - 1) / n2
    effect, se = m2 - m1, math.sqrt(a + b)
    if se < 1e-12:
        return effect, effect, effect, 0.0 if abs(effect) > 1e-12 else 1.0
    df = (a + b) ** 2 / (a * a / (n1 - 1) + b * b / (n2 - 1))
    half = t95(df) * se
    return effect, effect - half, effect + half, t_pvalue(effect / se, df)


def label(low, high, margin):
    """`changed` when the whole interval lies beyond +margin or beyond −margin, `stable` when it lies within ±margin,
    `cannot tell` otherwise."""
    low, high, margin = _r(low), _r(high), _r(margin)
    if low > margin or high < -margin:
        return CHANGED
    if low >= -margin and high <= margin:
        return STABLE
    return CANNOT_TELL


def bh(pvalues):
    """The Benjamini–Hochberg adjusted p-values (q) of `pvalues`, in their order."""
    m = len(pvalues)
    out, running = [None] * m, 1.0
    for rank, i in reversed(list(enumerate(sorted(range(m), key=lambda i: pvalues[i]), 1))):
        running = min(running, pvalues[i] * m / rank)
        out[i] = running
    return out


def compare_runs(before, now):
    """{before, now, effect, low, high, p, provisional, runs} of two lists of run values: each side's mean, the difference
    of the two, and, when each side holds more than `PROVISIONAL_RUNS` runs, its interval and p-value. None when a side
    holds none."""
    if not before or not now:
        return None
    a, b = sum(before) / len(before), sum(now) / len(now)
    out = {"before": _r(a), "now": _r(b), "effect": _r(b - a), "low": None, "high": None, "p": None,
           "provisional": len(before) <= PROVISIONAL_RUNS or len(now) <= PROVISIONAL_RUNS,
           "runs": {"before": len(before), "now": len(now)}}
    if not out["provisional"]:
        effect, low, high, p = welch(before, now)
        out.update(effect=_r(effect), low=_r(low), high=_r(high), p=_r(p))
    return out


def headline(before, now, margin):
    """A headline: `compare_runs` with its `label` against `margin`, before the Benjamini–Hochberg test; a provisional one
    has no label."""
    out = compare_runs(before, now)
    if out is not None:
        out.update(label=None if out["provisional"] else label(out["low"], out["high"], margin), q=None)
    return out


def adjust(headlines):
    """The Benjamini–Hochberg test over a period's `headlines` (a list of headline dicts, changed in place): each one with a
    p-value gets its `q`, and a `changed` whose q exceeds `FDR` becomes `cannot tell`."""
    tested = [h for h in headlines if h and h["p"] is not None]
    for h, q in zip(tested, bh([h["p"] for h in tested])):
        h["q"] = _r(q)
        if h["label"] == CHANGED and h["q"] > FDR:
            h["label"] = CANNOT_TELL
    return headlines


# --- run values on the record's cells -----------------------------------------------

def row_value(row, metric):
    """A cell's value in one run, its rounds averaged: the mean score, or the share of the run's answers in the cell that
    count for `metric`. None when the run has no answer to count there."""
    if metric == "mean":
        return row["mean"] if row.get("judged") and row.get("mean") is not None else None
    part, whole = SHARES[metric]
    total = row.get(whole) or 0
    return (row.get(part) or 0) / total if total else None


def run_values(cells, metric):
    """[value] of each run of a bucket's `cells` (cell table entries), in run order: per run, the equal-weight mean over the
    cells it answered of its value in each."""
    found = defaultdict(list)
    for c in cells:
        for row in c["runs"]:
            v = row_value(row, metric)
            if v is not None:
                found[row["run"]].append(v)
    return [sum(vs) / len(vs) for _, vs in sorted(found.items(), key=lambda kv: str(kv[0]))]


def _key(c):
    return c["model"], c["question"], c["criteria"]


def label_record(rec, asked, given):
    """Add to a project's record its `headlines` and its `screen`, on the cells both buckets hold. `headlines` holds the
    project's mean, presence, favourable and current (where a common cell states a fact term) under `project`, and each
    dimension's mean under `dimensions`, labelled before the Benjamini–Hochberg test. `screen` ranks, per metric, the
    question × assistant cells by the absolute difference of their run values, with the interval and the runs of each,
    and labels none. With no common cell, both are null."""
    if not rec.get("common"):
        rec.update(headlines=None, screen=None)
        return rec
    common = {_key(c) for c in rec["common"]}
    now = [c for c in rec["bucket"]["cells"] if _key(c) in common]
    before = [c for c in rec["before"]["cells"] if _key(c) in common]
    dimension = {q["key"]: d["key"] for d in asked for q in d["questions"]}

    def compared(metric, keep=lambda c: True):
        return headline(run_values([c for c in before if keep(c)], metric),
                        run_values([c for c in now if keep(c)], metric), margin_of(metric, given))
    project = {m: h for m in METRICS for h in [compared(m)] if h}
    dims = {}
    for d in asked:
        h = compared("mean", lambda c, d=d["key"]: dimension.get(c["question"]) == d)
        if h:
            dims[d["key"]] = {"mean": h}
    screen = {}
    by_key = {_key(c): c for c in before}
    for metric in METRICS:
        rows = []
        for c in now:
            found = compare_runs([v for v in (row_value(r, metric) for r in by_key[_key(c)]["runs"]) if v is not None],
                                 [v for v in (row_value(r, metric) for r in c["runs"]) if v is not None])
            if found:
                del found["p"], found["provisional"]
                rows.append({"model": c["model"], "question": c["question"], "criteria": c["criteria"], **found})
        if rows:
            screen[metric] = sorted(rows, key=lambda r: (-abs(r["effect"]), r["question"], r["model"]))
    rec.update(headlines={"project": project, "dimensions": dims}, screen=screen)
    return rec


def headlines_of(rec):
    """The headline dicts of a project's record: its project metrics, then each dimension's mean."""
    found = (rec or {}).get("headlines") or {}
    return [*(found.get("project") or {}).values(), *(h for d in (found.get("dimensions") or {}).values() for h in d.values())]


def label_records(records, asked, given):
    """Label every project's record of one period (`records`, {project key: record}; `asked`, {project key: the period's
    dimensions}) and run the Benjamini–Hochberg test over all their headlines together."""
    for key, rec in records.items():
        label_record(rec, asked.get(key) or [], given)
    adjust([h for rec in records.values() for h in headlines_of(rec)])
    return records
