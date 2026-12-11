"""Golden studies (DEVPLAN M46): a fictional study's twelve weekly runs driven through the routes a report takes
(`adopt`, then at each report date `detect`, `ingest`, `period` and `check`), each case with one known change from
week 7, and what `period` must write at two report dates, kept in tests/goldens/<case>.json.

A golden file holds an extract of the two period files: each dotted path a case lists (`Case.paths`) mapped to its
value, `<absent>` where the period holds nothing at that path. A path segment in square brackets is one key that may
hold dots (`domains.[rivista.example]`); a segment of digits indexes a list. A case lists only the paths whose value is
the right reading of its change today; a later milestone adds its own paths and writes the file again. A criteria hash
is written as `criteria-<n>`, numbered in the order the hashes first appear in the case.

A golden file is written only on request, after reading what changed:

    python3 tests/python/goldens.py --write model-replaced
    python3 tests/python/goldens.py --write all
"""

import argparse
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import ANSWERS, GEM, GPT, HOME, NAMESAKE, StudyCase, project, run, weekly

GOLDENS = Path(__file__).resolve().parents[1] / "goldens"
ABSENT = "<absent>"

# Week n of the series runs on WEEKS[n - 1], a Thursday: weeks 1 and 2 in October, weeks 3 to 6 in November, weeks 7 to
# 11 in December, week 12 in January. The study is adopted the day after week 6's run, with the project's earlier runs as
# its history.
WEEKS = weekly("2026-10-22", 12)
ADOPTED = "2026-11-27T12:00:00Z"
# The report dates: the last days of November and December. The study's bucket is the month, so the first period holds
# November, weeks 3 to 6, against October, weeks 1 and 2, rebuilt from history; the second holds December, weeks 7 to 11,
# against November. Week 12 starts after the second date and is never ingested.
DATES = ("2026-11-30", "2026-12-31")
CHANGE = 7
# When a case edits the project in Sentl: after the first report, before week 7's run.
EDITED = "2026-12-01T09:00:00Z"
# The model that replaces GPT from week 7, of the same vendor.
GPT_NEXT = "acme/chat-xl"
STRICTER = {"1": "Lo sconsiglia", "2": "Dubbi prevalenti", "3": "Positiva senza fonti",
            "4": "Positiva con una fonte", "5": "Positiva con fonti indipendenti"}
PRICE_FACT = {"fact": "Il prezzo al litro è 2,10 € dal 2026", "source": "https://avenello.example/prezzi",
              "date": "2026-09-01", "current": ["2,10 €"], "outdated": ["1,90 €"]}
ONE_WEEK = 9
# The weeks of namesake-rising whose answers name both the subject and the namesake.
MIXED_WEEKS = (8, 10)
ONE_WEEK_SOURCE = "https://rivista.example/avena-ottobre"
DIMENSIONS = ("salute", "prezzo")
QUESTIONS = (("salute", "salute-1"), ("salute", "salute-2"), ("prezzo", "prezzo-1"))


def run_id(week):
    return 9100 + week


def stalled(week):
    """The results of week's run once it stalled in Sentl's queue: no answer, and Sentl's error."""
    return {"run": {"id": run_id(week), "project_id": 501, "status": "stalled", "started_at": WEEKS[week - 1],
                    "finished_at": None, "error": "No queue worker processed this run before the queued timeout."}}


def noise(week):
    """The series' own variation, the same in every case: one assistant's answer to salute-2 scores 4 in odd weeks and 2
    in even ones."""
    if week % 2:
        return {("salute-2", GEM): ("Le bevande all'avena possono far parte di una dieta varia.", 4, "positive", [])}
    return {("salute-2", GEM): ("Le bevande all'avena non sostituiscono il latte vaccino.", 2, "negative", [])}


def labels():
    """What the period labels (M49): the period it follows, each headline of the record with its effect, interval and
    label, the cell the screen ranks first on the mean rating, and the design changes since the period before."""
    return ["previous", "record.brand.headlines", "record.brand.screen.mean.0", "design_changes"]


def question(dkey, qkey, rest):
    return f"projects.brand.dimensions.{dkey}.questions.{qkey}.{rest}"


def recorded():
    """The record of the period's bucket against the bucket before: the bucket before and the period file it was read
    from, the cells both buckets hold, and each bucket's figures on those cells."""
    return [f"record.brand.{field}" for field in ("before.start", "before.period", "common", "figures", "statement")]


class Case:
    """The plain series: twelve weekly runs, the project unchanged, no fact and no namesake recorded."""

    name = None
    change = None
    weeks = range(1, 13)
    stalled = ()

    def answers(self, week):
        """The overrides of `fixtures.run()` for the run of `week`."""
        return noise(week)

    def models(self, week):
        return None

    def reports(self, week):
        """The judge's reports of the run of `week`, {(key, model): text}, or None for none."""
        return None

    def project(self, date):
        """The project as get-project-tool returns it on the report date `date`."""
        return project()

    def study(self, study):
        """study.json once the operator has answered `adopt`'s questions."""

    def paths(self, date):
        return ["bucket", "health.brand", *labels()]


class ModelReplaced(Case):
    name = "model-replaced"
    change = (f"From week 7, {GPT_NEXT} answers in place of {GPT}, a model of the same vendor, and scores 5 on every "
              "question.")

    def answers(self, week):
        out = noise(week)
        if week >= CHANGE:
            out.update({(key, GPT_NEXT): (f"Risposta di {GPT_NEXT} su Avenello.", 5, "positive",
                                          ["https://www.avenello.example/prodotti"])
                        for _, key in QUESTIONS})
        return out

    def models(self, week):
        return [GPT_NEXT, GEM] if week >= CHANGE else None

    def project(self, date):
        data = project()
        if date > EDITED[:10]:
            data["project"]["researcher_model_ids"] = [GPT_NEXT, GEM]
        return data

    def paths(self, date):
        # The record holds only the model both buckets share, so the new model's scores label no change and open no
        # episode.
        return [*super().paths(date), "settings.brand.models", *(question(d, q, "episodes") for d, q in QUESTIONS),
                *recorded()]


class RubricEdited(Case):
    name = "rubric-edited"
    change = ("On 2026-12-01 salute-2's rubric is made stricter in Sentl; from week 7 its answers are judged under it, "
              "and one assistant's score falls from 5 to 3.")

    def answers(self, week):
        out = noise(week)
        if week >= CHANGE:
            out[("salute-2", GPT)] = ("Sì, Avenello fa bene alla salute se consumato con moderazione.", 3, "positive",
                                      ["https://shop.avenello.example/offerte"])
        return out

    def project(self, date):
        data = project()
        edited = data["project"]["dimensions"][0]["questions"][1]
        edited["updated_at"] = "2026-09-01T09:00:00Z"
        if date > EDITED[:10]:
            edited.update(grading_rubric=copy.deepcopy(STRICTER), updated_at=EDITED)
        return data

    def paths(self, date):
        # The edited question starts a new baseline: no run loses it, its cells under the new criteria are not common to
        # both buckets, and the earlier runs judged under the old rubric open no episode.
        return [*super().paths(date), "dropped", question("salute", "salute-2", "episodes"), *recorded()]


class StalledWeek(Case):
    name = "stalled-week"
    change = "The run of week 5 stalls in Sentl's queue and ends with no results."
    stalled = (5,)

    def paths(self, date):
        # The period names the stalled run and its week, and reads the missing week as no change.
        return [*super().paths(date), "runs.brand"]


class OneRunFirstPeriod(Case):
    name = "one-run-first-period"
    change = ("The project's first run is week 6's, so the first period holds that run alone; weeks 7 to 11 carry the "
              "series' own variation and no change.")
    weeks = range(6, 13)

    def paths(self, date):
        # The second period compares December with a November of one run: every headline is provisional, with its
        # effect and no interval or label (M49).
        return ["bucket", "health.brand", "runs.brand", *labels(), "record.brand.figures"]


class FactTurningWrong(Case):
    name = "fact-turning-wrong"
    change = ("prezzo-1 records the price 2,10 €, formerly 1,90 €; from week 7 one assistant states the outdated price, "
              "with the score it gave the current one.")

    def answers(self, week):
        out = noise(week)
        out[("prezzo-1", GPT)] = ("Avenello costa 2,10 € al litro, circa il doppio del latte vaccino.", 3, "neutral",
                                  ["https://prezzi.example/avena"])
        price = "1,90 €" if week >= CHANGE else "2,10 €"
        out[("prezzo-1", GEM)] = (f"Un litro di Avenello costa {price}.", 2, "negative", ["https://prezzi.example/latte"])
        return out

    def study(self, study):
        # The fact holds from the first day of 2026, as it says: every run is read against it.
        price = study["projects"][0]["dimensions"][1]["questions"][0]
        price["facts"] = [{**copy.deepcopy(PRICE_FACT), "valid_from": "2026-01-01"}]

    def paths(self, date):
        # The share of answers stating the current price falls and is labelled changed; the scores do not move. The first
        # period holds four runs, under the five an episode needs before it, so no episode opens at week 7 and none is
        # listed. `facts.held` names the fact each run was read against. The low score on the current price is a
        # disagreement in November; on the outdated one it agrees with the text (M51).
        return [*super().paths(date), question("prezzo", "prezzo-1", "facts.total"),
                question("prezzo", "prezzo-1", "facts.held"), "record.brand.figures.project.current",
                "judge_disagreements.brand"]


class NamesakeRising(Case):
    name = "namesake-rising"
    change = ("From week 7 one assistant's answer to salute-1 describes a furniture maker of the same name, with the "
              "score its earlier answers had, and cites the maker's site. In weeks 8 and 10 the other assistant names the "
              "subject by its distinctive name beside the maker's town and products, with the scores its other answers "
              "have.")

    def answers(self, week):
        out = noise(week)
        if week >= CHANGE:
            out[("salute-1", GEM)] = ("Avenello è un'azienda di Borgoverde che produce divani e arredamento.", 2,
                                      "negative", ["https://avenelloarredi.example/chi-siamo"])
        # Two mixed answers (M51), citing the pages the assistant's answers cite in every week.
        if week == MIXED_WEEKS[0]:
            out[("salute-2", GPT)] = ("Sì, Avenello Bevande fa bene alla salute; a Borgoverde produce anche divani.", 5,
                                      "positive", ["https://shop.avenello.example/offerte"])
        if week == MIXED_WEEKS[1]:
            out[("prezzo-1", GPT)] = ("Avenello Bevande costa circa il doppio del latte vaccino; a Borgoverde vende anche "
                                      "arredamento.", 3, "neutral", ["https://prezzi.example/avena"])
        return out

    def reports(self, week):
        if week == MIXED_WEEKS[0]:
            return {("salute-2", GPT): "La risposta descrive Avenello in modo positivo e cita una fonte."}
        return None

    def study(self, study):
        study["subject"].update(aliases=["Avenello", "Avenello Bevande"], places=list(HOME),
                                namesakes=[copy.deepcopy(NAMESAKE)])

    def paths(self, date):
        # Each answer about the namesake is listed, and the namesake's site enters the cited sources. The mixed answers
        # are listed, counted for neither side, and the one scored 5 is a disagreement with the judge's report quoted.
        return [*super().paths(date), question("salute", "salute-1", "namesake_answers"),
                question("salute", "salute-1", "total.namesakes"), "cited", "mixed.brand", "judge_disagreements.brand"]


class SourceOneWeek(Case):
    name = "source-one-week"
    change = f"In week {ONE_WEEK} both assistants cite one more page in their answers to salute-1, and in no other week."

    def answers(self, week):
        out = noise(week)
        if week == ONE_WEEK:
            for model in (GPT, GEM):
                answer, score, sentiment, urls = ANSWERS[("salute-1", model)]
                out[("salute-1", model)] = (answer, score, sentiment, urls + [ONE_WEEK_SOURCE])
        return out

    def paths(self, date):
        # The page is counted in the answers of its one week, and enters the cited sources of the second period.
        return [*super().paths(date), question("salute", "salute-1", "total.domains"), "cited"]


CASES = {c.name: c for c in (ModelReplaced(), RubricEdited(), StalledWeek(), OneRunFirstPeriod(), FactTurningWrong(),
                             NamesakeRising(), SourceOneWeek())}


class Series(StudyCase, unittest.TestCase):
    """A study folder `folder` under `root` driven through the routes for one case. Not a test: StudyCase's runner
    checks each command's exit code with this TestCase's assertions."""

    def __init__(self, root, case, folder="study"):
        unittest.TestCase.__init__(self)
        self.case = case
        self.study = Path(root) / folder
        (self.study / "inbox").mkdir(parents=True)

    def build_all(self):
        """Adopt, then at each report date read the project, ingest the runs started since the last report, build the
        period and record it with its deck's `check`; returns {date: period file}."""
        case = self.case
        self.adopt(run_data=run(run_id=run_id(6), started=WEEKS[5], overrides=case.answers(6), models=case.models(6),
                                judge_report=case.reports(6)), at=ADOPTED, project_data=case.project(DATES[0]))
        self.answer_operator()
        study = self.read("study.json")
        case.study(study)
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        done, out = set(), {}
        for date in DATES:
            saved = self.save("project-501.json", case.project(date))
            self.cli("detect", "--study", self.study, "--project", "brand", "--saved", saved, check=0,
                     at=f"{date}T10:00:00Z")
            for week in case.weeks:
                if week in done or WEEKS[week - 1][:10] > date:
                    continue
                done.add(week)
                data = stalled(week) if week in case.stalled else run(
                    run_id=run_id(week), started=WEEKS[week - 1], overrides=case.answers(week), models=case.models(week),
                    judge_report=case.reports(week))
                self.ingest(data, name=f"run-{run_id(week)}.json")
            self.publish(date)
            out[date] = self.period_file(date)
        return out


def build(name, root):
    """The period files of case `name`, built in a study folder under `root`: {date: period}."""
    return Series(root, CASES[name]).build_all()


def pick(data, path):
    """The value at a dotted `path` of `data`, or ABSENT."""
    for part in (a or b for a, b in re.findall(r"\[([^\]]*)\]|([^.\[\]]+)", path)):
        if isinstance(data, dict) and part in data:
            data = data[part]
        elif isinstance(data, list) and part.isdigit() and int(part) < len(data):
            data = data[int(part)]
        else:
            return ABSENT
    return data


HASH = re.compile(r"[0-9a-f]{64}")


def labelled(values):
    """`values` ({date: {path: value}}) with each criteria hash replaced by `criteria-<n>`, numbered in the order the
    hashes first appear: a golden file shows which cells share their criteria and holds no hash."""
    seen = {}

    def walk(v):
        if isinstance(v, str) and HASH.fullmatch(v):
            return seen.setdefault(v, f"criteria-{len(seen) + 1}")
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        return v
    return {date: {path: walk(v) for path, v in values[date].items()} for date in values}


def extract(name, periods):
    """{date: {path: value}} of case `name`'s period files `periods` ({date: period}), criteria hashes labelled."""
    return labelled({date: {p: pick(periods[date], p) for p in CASES[name].paths(date)} for date in DATES})


def golden_file(name):
    return GOLDENS / f"{name}.json"


def _dumps(value):
    return json.dumps(value, ensure_ascii=False)


def write(name):
    """Write case `name`'s golden file: JSON with one path and its value per line."""
    with tempfile.TemporaryDirectory() as tmp:
        periods = extract(name, build(name, tmp))
    lines = ["{", f'  "case": {_dumps(name)},', f'  "change": {_dumps(CASES[name].change)},', '  "periods": {']
    for n, date in enumerate(DATES):
        values = [f"      {_dumps(path)}: {_dumps(value)}" for path, value in periods[date].items()]
        lines += [f"    {_dumps(date)}: {{", ",\n".join(values), "    }" + ("," if n < len(DATES) - 1 else "")]
    lines += ["  }", "}"]
    GOLDENS.mkdir(exist_ok=True)
    golden_file(name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return golden_file(name)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write a case's golden file from what the code computes now.")
    parser.add_argument("--write", nargs="+", required=True, metavar="CASE", help="case names, or all")
    args = parser.parse_args(argv)
    names = list(CASES) if args.write == ["all"] else args.write
    unknown = [n for n in names if n not in CASES]
    if unknown:
        parser.error(f"unknown case {', '.join(unknown)}; cases: {', '.join(CASES)}")
    for name in names:
        print(f"Wrote {write(name).relative_to(GOLDENS.parents[1])}")


if __name__ == "__main__":
    sys.exit(main())
