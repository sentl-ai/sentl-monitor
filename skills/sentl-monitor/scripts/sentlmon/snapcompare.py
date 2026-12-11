"""`compare`: what changed between two snapshots of one subject that were not promoted. `report` compares a
promoted study with its snapshot, so this serves only two one-off reads with no study between them. The figures
come from the runs of the two snapshots, restricted to the assistants both sides asked, and each difference is labelled
as §What counts as a change labels a headline: a side of three runs or fewer gives the difference with no label."""

from collections import defaultdict
from pathlib import Path

from .check import _order, _sections, leaks
from .common import (Refused, Study, fmt_date, fmt_decimal, fmt_percent, load_json, match_key, measured, public_name, write_json,
                     write_text)
from . import labels
from .i18n import COMPARE, COMPARE_ORDER, SECTIONS, fill, join
from .period import Reader
from .since import models_of


class _Side:
    """One snapshot folder: its period, its project and its questions as the run asked them."""

    def __init__(self, root):
        self.folder = Study(root)
        self.study = self.folder.study
        if self.study.get("kind") != "snapshot":
            raise Refused(f"{root} is not a snapshot: a monitored study compares its periods with report")
        dated = [p for p in self.folder.path("history", "periods").glob("*.json") if "." not in p.stem]
        if not dated:
            raise Refused(f"{root} has no period: run period there first")
        self.period = load_json(max(dated))
        self.date = self.period["date"]
        projects = measured(self.study, self.period)
        if len(projects) > 1:
            raise Refused(f"{root} holds {len(projects)} snapshots ({', '.join(p['key'] for p, _ in projects)}): "
                          "compare reads folders of one snapshot each; read the two decks side by side")
        self.project, dimensions = projects[0]
        self.bound = self.folder.binding["projects"][self.project["key"]]
        self.block = self.period["projects"][self.project["key"]]
        self.dimensions = dimensions
        self.questions = {q["key"]: {"text": q["text"], "dimension": d["key"], "id": self.bound["questions"].get(q["key"])}
                          for d in dimensions for q in d["questions"]}

    def name(self, model):
        return self.period.get("names", {}).get(model) or public_name(model, {})


def _pairs(first, second):
    """The two keys of each question: by Sentl's id within one project, by text across two."""
    same = first.bound["project_id"] == second.bound["project_id"]

    def index(side):
        return {(q["id"] if same else match_key(q["text"])): k for k, q in side.questions.items()}

    a, b = index(first), index(second)
    only = [(side, [side.questions[keys[x]]["text"] for x in keys if x not in other])
            for side, keys, other in ((first, a, b), (second, b, a))]
    if any(texts for _, texts in only):
        shown = "; ".join(f"only on {side.date}: " + ", ".join(f"«{t}»" for t in texts) for side, texts in only if texts)
        raise Refused(f"the two snapshots do not ask the same questions ({shown}): compare needs the same questions on "
                      "both sides")
    return [(a[x], b[x]) for x in a]


def _dimensions(first, second, pairs):
    """Each dimension of the first side with its questions and the one dimension that holds them on the second."""
    grouped = {}
    for ka, kb in pairs:
        grouped.setdefault(first.questions[ka]["dimension"], []).append((ka, kb))
    out = []
    for d in first.dimensions:
        keys = grouped.get(d["key"], [])
        others = {second.questions[kb]["dimension"] for _, kb in keys}
        if len(others) != 1:
            raise Refused(f"the questions of the dimension {d['name']} sit in {len(others)} dimensions of the snapshot of "
                          f"{second.date}: compare needs the same dimensions on both sides")
        out.append((d, others.pop(), [ka for ka, _ in keys], [kb for _, kb in keys]))
    return out


def _run_values(side, key, questions, models, reader):
    """{mean, presence: [the value of each run]} of the side's runs on one dimension: per run, the equal-weight mean over
    the cells (question × assistant) it answered of the cell's mean score, and of the share of its answers there that name
    the subject. The mean is left out when the side's dimension has no figure."""
    out = {"mean": [], "presence": []}
    for run_id in side.period["runs"].get(side.project["key"], []):
        scores, named = defaultdict(list), defaultdict(list)
        for r in side.folder.run(side.project["key"], run_id)["responses"]:
            if r["match"] == "unmatched" or r["question"] not in questions or r["model"] not in models:
                continue
            if r["score"] is not None:
                scores[(r["question"], r["model"])].append(r["score"])
            if r["answer"] is not None:
                named[(r["question"], r["model"])].append(reader.position(r["answer"]) is not None)
        if scores:
            out["mean"].append(sum(sum(v) / len(v) for v in scores.values()) / len(scores))
        if named:
            out["presence"].append(sum(sum(v) / len(v) for v in named.values()) / len(named))
    if not side.block["dimensions"][key]["total"].get("figure"):
        out["mean"] = []
    return out


def _difference(metric, h, t, lang):
    """The difference of a headline as the row writes it, with its label unless it is provisional."""
    if metric == "mean":
        diff = round(h["effect"], 1)
        shown = fmt_decimal(abs(diff), lang)
    else:
        diff = round(h["effect"] * 100)
        shown = t["points"][abs(diff) != 1].format(n=abs(diff))
    sign = "+" if diff > 0 else "\u2212" if diff < 0 else ""
    text = f"{t['score_word' if metric == 'mean' else 'presence_word']} {sign}{shown}"
    return text if h["provisional"] else f"{text}, {t['labels'][h['label']]}"


def _row(name, a, b, given, t, lang):
    """A dimension's row: each side's score and presence, the mean of its runs' values, and the change between them."""
    found = {m: labels.headline(a[m], b[m], labels.margin_of(m, given)) for m in ("mean", "presence")}
    score = [fmt_decimal(sum(v) / len(v), lang) if v else t["no_figure"] for v in (a["mean"], b["mean"])]
    presence = [fmt_percent(sum(v) / len(v)) if v else t["no_figure"] for v in (a["presence"], b["presence"])]
    return found, (name, score, presence)


def _line(found, shown, t, lang):
    name, score, presence = shown
    parts = [_difference(m, h, t, lang) if h else f"{t['score_word' if m == 'mean' else 'presence_word']} "
             f"{t['no_figure']}" for m, h in found.items()]
    if any(h and h["provisional"] for h in found.values()):
        parts.append(t["provisional"].format(runs=labels.PROVISIONAL_RUNS))
    return f"| {name} | {score[0]} | {score[1]} | {presence[0]} | {presence[1]} | {'; '.join(parts)} |"


def write(first_root, second_root):
    first, second = _Side(first_root), _Side(second_root)
    if first.date >= second.date:
        raise Refused(f"{first_root} is of {first.date} and {second_root} of {second.date}: pass the earlier snapshot "
                      "first")
    lang = second.study["market"]["language"]
    t = COMPARE[lang]
    a_models, b_models = models_of(first.block), models_of(second.block)
    models = sorted(a_models & b_models)
    if not models:
        raise Refused("the two snapshots share no assistant: nothing can be compared")
    pairs = _pairs(first, second)
    dates = [fmt_date(s.date, lang) for s in (first, second)]
    given = labels.margins(second.study)
    readers = (Reader(first.study), Reader(second.study))
    found = [_row(d["name"], _run_values(first, d["key"], set(qa), set(models), readers[0]),
                  _run_values(second, other, set(qb), set(models), readers[1]), given, t, lang)
             for d, other, qa, qb in _dimensions(first, second, pairs)]
    # The Benjamini–Hochberg test runs over every row's score and presence together.
    labels.adjust([h for headlines, _ in found for h in headlines.values()])
    rows = [_line(headlines, shown, t, lang) for headlines, shown in found]
    held = [len(s.period["runs"].get(s.project["key"], [])) for s in (first, second)]
    limits = [t["limits"] if held == [1, 1] else t["limits_runs"].format(first=held[0], second=held[1],
                                                                       runs=labels.PROVISIONAL_RUNS)]
    if a_models != b_models:
        limits.append(t["shared"].format(models=join([second.name(m) for m in models], lang)))
    head = [t["dimension"], *[fill(t["score"], lang, date=d) for d in dates], *[fill(t["presence"], lang, date=d) for d in dates],
            t["change"]]
    subject = second.study["subject"]["label"]
    sections = SECTIONS[lang]
    text = [f"# {t['title'].format(subject=subject)}", "",
            f"## 1. {sections['purpose']}", "",
            fill(t["purpose"], lang, subject=subject, first=dates[0], second=dates[1], questions=len(pairs),
                                models=join([second.name(m) for m in models], lang)), "",
            f"## 2. {sections['changes']}", "",
            "| " + " | ".join(head) + " |", "|" + "---|" * len(head), *rows, "",
            t["rule"].format(subject=subject, score=fmt_decimal(given["mean"], lang),
                             presence=fmt_decimal(given["share"] * 100, lang).rstrip("0").rstrip(",."),
                             runs=labels.PROVISIONAL_RUNS), "",
            f"## 3. {sections['limits']}", "", *limits, ""]
    report = second.folder.path("reports", f"{second.date}.compare.md")
    write_text(report, "\n".join(text))
    write_json(second.folder.path("history", "compare", f"{second.date}.json"),
               {"schema": "sentl-monitor/compare@1", "first": {"folder": str(Path(first_root).resolve()), "date": first.date},
                "second": {"date": second.date}, "rows": rows, "limits": limits})
    return f"Wrote {report}: {len(rows)} dimensions, {len(pairs)} questions. Run check on it."


def check(root, report):
    """The problems of a compare report: its order, its rows as `compare` wrote them, its limits, and nothing of the
    machine in the text."""
    side = _Side(root)
    path = Path(report)
    saved = side.folder.path("history", "compare", f"{path.name.split('.')[0]}.json")
    if not saved.exists():
        raise Refused(f"{path.name} has no record in history/compare: run compare again")
    data = load_json(saved)
    text = path.read_text(encoding="utf-8")
    lang = side.study["market"]["language"]
    found, problems = _sections(text, lang)
    problems += _order([k for k, _ in found], COMPARE_ORDER, lang)
    problems += [f"a row differs from the two snapshots: {row}" for row in data["rows"] if row not in text]
    limits = dict(found).get("limits", "")
    problems += [f"the limits lost this line: {line}" for line in data["limits"] if line not in limits]
    return problems + leaks(side.folder, side.study, side.period, text, side.folder.binding)
