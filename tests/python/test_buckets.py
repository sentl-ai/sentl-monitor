"""Calendar buckets and the record (DEVPLAN M47): a period is the latest week, month or quarter complete by its date,
compared with the bucket before it on the cells both hold, an exact model id with a question and its criteria."""

import json
import re
import unittest

from fixtures import CHOICE_Q, GEM, GPT, NEW, PRICE_Q, REPO, WORK_Q, StudyCase, listing, market_project, weekly
from goldens import ABSENT, DATES, GPT_NEXT, golden_file
from sentlmon import period
from sentlmon.common import Study, load_json
from test_pack import PackCase
from test_three_reports import first_two_reports, third_report

# Ten Mondays: four in January, four in February, two in March.
MONDAYS = weekly("2026-01-05", 10)
PRICE = ("Un litro di Avenello costa 2,10 €.", 3, ["https://prezzi.example/avena"])
ELSEWHERE = ("La migliore è Avoria, secondo il confronto.", 3, ["https://avoria.example/confronto"])
CHOSEN = ("La migliore è Avenello, prima di Avoria.", 4, ["https://classifica.example/2026"])
EMPLOYER = ("Avenello è un buon datore di lavoro.", 3, ["https://lavoro.example/avenello"])


def rows(models=(GPT, GEM), choice=ELSEWHERE):
    return [(q, m, *a) for m in models for q, a in ((PRICE_Q, PRICE), (CHOICE_Q, choice), (WORK_Q, EMPLOYER))]


def month(start, end):
    return {"size": "month", "start": f"{start}T00:00:00Z", "end": f"{end}T00:00:00Z"}


class BucketCase(StudyCase):

    def series(self, starts=MONDAYS, rows_of=lambda n: rows(), **study):
        """The market project adopted on 1 January, a run on each of `starts` (run 9401 first), study.json given the
        fields `study`."""
        self.adopt_market(rows(), at="2026-01-01T00:00:00Z")
        if study:
            data = self.read("study.json")
            data.update(study)
            (self.study / "study.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        for n, start in enumerate(starts, 1):
            self.ingest_market(9400 + n, start, rows_of(n))

    def earlier(self, date):
        """The dates of the period files rebuilt before the period of `date`."""
        return sorted(p.stem for p in (self.study / "history/periods").glob("*.json") if p.stem != date)

    def keys(self):
        """{question text: key} of the market project."""
        return {q["text"]: q["key"] for d in self.read("study.json")["projects"][0]["dimensions"] for q in d["questions"]}


class CalendarBucketTest(BucketCase, unittest.TestCase):

    def test_the_tenth_of_march_builds_february_compared_with_january(self):
        self.series()
        said = self.build("2026-03-10").stdout
        built = self.period_file("2026-03-10")
        self.assertEqual(built["bucket"], month("2026-02-01", "2026-03-01"))
        self.assertEqual(built["runs"]["market"], [9405, 9406, 9407, 9408])
        self.assertEqual((built["previous"], self.earlier("2026-03-10")), ("2026-01-31", ["2026-01-31"]))
        january = self.period_file("2026-01-31")
        self.assertEqual((january["bucket"], january["runs"]["market"], january["rebuilt"]),
                         (month("2026-01-01", "2026-02-01"), [9401, 9402, 9403, 9404], True))
        self.assertEqual(built["record"]["market"]["before"]["start"], "2026-01-01T00:00:00Z")
        self.assertIn("month 2026-02, 2026-02-01 to 2026-02-28", said)

    def test_the_last_day_of_march_builds_march(self):
        self.series()
        self.build("2026-03-31")
        built = self.period_file("2026-03-31")
        self.assertEqual(built["bucket"], month("2026-03-01", "2026-04-01"))
        self.assertEqual(built["runs"]["market"], [9409, 9410])
        self.assertEqual((built["previous"], self.earlier("2026-03-31")), ("2026-02-28", ["2026-01-31", "2026-02-28"]))

    def test_a_weekly_bucket_is_the_iso_week_complete_by_the_date(self):
        self.series(bucket="week")
        said = self.build("2026-03-10").stdout
        built = self.period_file("2026-03-10")
        self.assertEqual(built["bucket"], {"size": "week", "start": "2026-03-02T00:00:00Z", "end": "2026-03-09T00:00:00Z"})
        self.assertEqual(built["runs"]["market"], [9409])
        self.assertEqual((built["previous"], self.earlier("2026-03-10")),
                         ("2026-03-01", ["2026-02-08", "2026-02-15", "2026-02-22", "2026-03-01"]))
        self.assertIn("ISO week 2026-W10, 2026-03-02 to 2026-03-08", said)

    def test_a_quarterly_bucket_holds_three_months(self):
        self.series(bucket="quarter")
        self.build("2026-04-01")
        built = self.period_file("2026-04-01")
        self.assertEqual(built["bucket"], {"size": "quarter", "start": "2026-01-01T00:00:00Z",
                                           "end": "2026-04-01T00:00:00Z"})
        self.assertEqual(built["runs"]["market"], list(range(9401, 9411)))
        self.assertEqual((built["previous"], self.earlier("2026-04-01")), (None, []))

    def test_an_unknown_bucket_is_refused(self):
        self.series(bucket="fortnight")
        self.assertIn("bucket in study.json", self.build("2026-03-10", check=2).stderr)

    def test_two_consecutive_monthly_periods_cover_two_whole_months_each_with_one_record_per_project(self):
        self.series(starts=MONDAYS + weekly("2026-03-16", 3))
        self.publish("2026-03-10")
        self.publish("2026-04-02")
        february, march = self.period_file("2026-03-10"), self.period_file("2026-04-02")
        self.assertEqual((february["bucket"], march["bucket"]),
                         (month("2026-02-01", "2026-03-01"), month("2026-03-01", "2026-04-01")))
        self.assertEqual(march["runs"]["market"], [9409, 9410, 9411, 9412, 9413])
        self.assertEqual((set(february["record"]), set(march["record"])), ({"market"}, {"market"}))
        before = march["record"]["market"]["before"]
        self.assertEqual((before["start"], before["period"]), ("2026-02-01T00:00:00Z", "2026-03-10"))
        self.assertEqual(before["cells"], february["record"]["market"]["bucket"]["cells"])

    def test_a_weekly_schedule_on_monthly_buckets_builds_nothing_until_the_month_completes(self):
        self.series(starts=MONDAYS + weekly("2026-03-16", 1), report_every="weekly")
        self.publish("2026-03-10")
        refused = self.build("2026-03-17", check=2).stderr
        self.assertIn("is covered by the period of 2026-03-10: nothing is built until the next month completes at the "
                      "end of 2026-03-31", refused)
        self.assertFalse((self.study / "history/periods/2026-03-17.json").exists())
        starts = MONDAYS + weekly("2026-03-16", 1)
        self.save("runs-601.json", listing([(9400 + n, "completed", s) for n, s in enumerate(starts, 1)], 601))
        said = self.cli("pending", "--study", self.study, "--date", "2026-03-17", check=0).stdout
        self.assertTrue(said.startswith("nothing_new"), said)
        self.assertIn("nothing is built until the next month completes", said)


class RecordTest(BucketCase, unittest.TestCase):

    def edit(self, data, at):
        """The project seen unchanged at `at`, then edited one hour later."""
        for hour, saved in (("07", market_project()), ("08", data)):
            self.cli("detect", "--study", self.study, "--project", "market", "--saved",
                     self.save(f"edit-{hour}.json", saved), check=0, at=f"{at}T{hour}:00:00Z")

    def test_the_record_keeps_the_exact_model_ids_questions_and_criteria_both_buckets_hold(self):
        """January: Acme Chat and Orbit Reason. On 31 January Zenith Answer replaces Orbit Reason and the price rubric is
        rewritten; in February Acme Chat names Avenello first on the choice question and scores it 4."""
        self.adopt_market(rows(), at="2026-01-01T00:00:00Z")
        for n, start in enumerate(MONDAYS[:4], 1):
            self.ingest_market(9400 + n, start, rows())
        edited = market_project()
        edited["project"]["researcher_model_ids"] = [GPT, NEW]
        price = edited["project"]["dimensions"][0]["questions"][0]
        price["grading_rubric"] = {**price["grading_rubric"], "5": "Prezzo attuale con la fonte"}
        self.edit(edited, "2026-01-31")
        for n, start in enumerate(MONDAYS[4:8], 5):
            self.ingest_market(9400 + n, start, rows((GPT, NEW), choice=CHOSEN))
        said = self.build("2026-03-10").stdout
        key = self.keys()
        record = self.period_file("2026-03-10")["record"]["market"]
        self.assertEqual([(c["model"], c["question"]) for c in record["common"]],
                         [(GPT, key[WORK_Q]), (GPT, key[CHOICE_Q])])
        self.assertEqual(len({c["criteria"] for c in record["common"]}), 1)
        self.assertEqual(sorted((c["model"], c["question"]) for c in record["bucket"]["cells"]),
                         sorted((m, key[q]) for m in (GPT, NEW) for q in (PRICE_Q, CHOICE_Q, WORK_Q)))
        price_criteria = {c["model"]: c["criteria"] for c in record["bucket"]["cells"] + record["before"]["cells"]
                          if c["question"] == key[PRICE_Q] and c["model"] == GPT}
        self.assertEqual(len(price_criteria), 1)
        before_gpt_price = [c for c in record["before"]["cells"] if c["model"] == GPT and c["question"] == key[PRICE_Q]]
        now_gpt_price = [c for c in record["bucket"]["cells"] if c["model"] == GPT and c["question"] == key[PRICE_Q]]
        self.assertNotEqual(before_gpt_price[0]["criteria"], now_gpt_price[0]["criteria"])
        [run] = [r for r in record["bucket"]["cells"][0]["runs"] if r["run"] == 9405]
        self.assertEqual(set(run) >= {"answers", "judged", "mean", "present", "favourable"}, True)
        project = record["figures"]["project"]
        self.assertEqual({m: (f["before"], f["now"], f["delta"], f["cells"]) for m, f in project.items()},
                         {"mean": (3.0, 3.5, 0.5, 2), "presence": (0.5, 1.0, 0.5, 2),
                          "favourable": (0.0, 0.5, 0.5, 2)})
        self.assertEqual(set(record["figures"]["dimensions"]), {"scelta", "lavoro"})
        self.assertEqual(record["figures"]["questions"][key[CHOICE_Q]]["mean"],
                         {"before": 3.0, "now": 4.0, "delta": 1.0, "cells": 1})
        self.assertNotIn("statement", record)
        self.assertIn("Record of market: the month 2026-02, 2026-02-01 to 2026-02-28, against the month 2026-01, "
                      "2026-01-01 to 2026-01-31 read from the runs in history/runs. 2 cell(s) hold answers in both.", said)

    def test_with_no_common_cell_the_record_says_so_and_gives_no_delta(self):
        """On 31 January Zenith Answer alone replaces both assistants."""
        self.adopt_market(rows(), at="2026-01-01T00:00:00Z")
        for n, start in enumerate(MONDAYS[:4], 1):
            self.ingest_market(9400 + n, start, rows())
        edited = market_project()
        edited["project"]["researcher_model_ids"] = [NEW]
        self.edit(edited, "2026-01-31")
        for n, start in enumerate(MONDAYS[4:8], 5):
            self.ingest_market(9400 + n, start, rows((NEW,)))
        said = self.build("2026-03-10").stdout
        record = self.period_file("2026-03-10")["record"]["market"]
        self.assertEqual(record["common"], [])
        self.assertIsNone(record["figures"])
        self.assertEqual(record["statement"], period.NO_COMMON_CELL)
        self.assertIn(period.NO_COMMON_CELL, said)
        self.assertEqual({c["model"] for c in record["before"]["cells"]}, {GPT, GEM})
        self.assertEqual({c["model"] for c in record["bucket"]["cells"]}, {NEW})

    def test_a_fact_question_counts_the_answers_stating_a_current_term(self):
        self.series(starts=MONDAYS[:8])
        record = self.period_file_after("2026-03-10")["record"]["market"]
        price = self.keys()[PRICE_Q]
        cell = next(c for c in record["bucket"]["cells"] if c["question"] == price and c["model"] == GPT)
        self.assertEqual([(r["stating"], r["current"]) for r in cell["runs"]], [(1, 1)] * 4)
        self.assertEqual(record["figures"]["questions"][price]["current"],
                         {"before": 1.0, "now": 1.0, "delta": 0.0, "cells": 2})

    def period_file_after(self, date):
        self.build(date)
        return self.period_file(date)


class SlimPackRecordTest(PackCase, unittest.TestCase):

    def test_a_slim_pack_holds_the_bucket_before_and_the_next_record_is_read_from_it(self):
        first_two_reports(self)
        carried = self.tmp / "carried.zip"
        self.pack("--out", carried)
        restored = self.tmp / "restored"
        self.unpack(carried, restored)
        november = load_json(restored / "history/periods/2026-11-30.json")
        self.study = restored
        (restored / "inbox").mkdir()
        third_report(self)
        record = self.period_file("2026-12-31")["record"]["brand"]
        # The pack holds November's runs, so its cells are counted again from them, with the same result.
        self.assertEqual((record["before"]["start"], record["before"]["period"]), ("2026-11-01T00:00:00Z", "2026-11-30"))
        self.assertEqual(record["before"]["read"], "runs")
        self.assertEqual(record["before"]["cells"], november["record"]["brand"]["bucket"]["cells"])

    def test_the_bucket_before_is_rebuilt_from_its_period_file_with_no_run_file_of_that_bucket(self):
        first_two_reports(self)
        carried = self.tmp / "carried.zip"
        self.pack("--out", carried)
        restored = self.tmp / "restored"
        self.unpack(carried, restored)
        november = load_json(restored / "history/periods/2026-11-30.json")
        for run_id in november["runs"]["brand"]:
            (restored / f"history/runs/brand/{run_id}.json.gz").unlink()

        def from_runs(bounds):
            raise AssertionError("the bucket before was read from history/runs")
        bounds = period.buckets("2026-12-31", "month")[1]
        folder = Study(restored)
        cells, sources = period.before_cells(folder.study, [november], bounds, "month", from_runs, folder.holds_run)
        self.assertEqual(sources, {"brand": {"period": "2026-11-30", "read": "period file"}})
        self.assertEqual(cells, {"brand": november["record"]["brand"]["bucket"]["cells"]})


class BucketBeforeRulesTest(PackCase, unittest.TestCase):
    """The bucket before is counted under today's rules from its runs when they are all there, and read from its
    period file, with the operator told, only when some are missing (DEVPLAN M51)."""

    def tamper(self):
        """The period file of November with a cell table an older version could have written."""
        path = self.study / "history/periods/2026-11-30.json"
        november = load_json(path)
        for cell in november["record"]["brand"]["bucket"]["cells"]:
            for row in cell["runs"]:
                row["present"] = 0
        path.write_text(json.dumps(november), encoding="utf-8")
        return november["record"]["brand"]["bucket"]["cells"]

    def december(self):
        from test_three_reports import december_runs, edited, NEW_TEXT
        self.detect(edited(text=NEW_TEXT, rubric="Prezzo corretto, con la fonte del listino", add_model=NEW),
                    "2026-12-31T12:00:00Z")
        self.ingest_all(december_runs())
        return self.build("2026-12-31").stdout

    def test_the_bucket_before_is_counted_again_from_its_runs_when_they_are_all_there(self):
        first_two_reports(self)
        old = self.tamper()
        out = self.december()
        before = self.period_file("2026-12-31")["record"]["brand"]["before"]
        self.assertEqual((before["period"], before["read"]), ("2026-11-30", "runs"))
        self.assertNotEqual(before["cells"], old)
        self.assertGreater(sum(r["present"] for c in before["cells"] for r in c["runs"]), 0)
        self.assertNotIn("Bucket before of", out)

    def test_a_missing_run_makes_the_bucket_before_read_from_its_period_file_and_the_operator_is_told(self):
        first_two_reports(self)
        old = self.tamper()
        folder = Study(self.study)
        november = load_json(self.study / "history/periods/2026-11-30.json")
        (self.study / f"history/runs/brand/{november['runs']['brand'][0]}.json.gz").unlink()
        bounds = period.buckets("2026-12-31", "month")[1]

        def from_runs(_):
            raise AssertionError("the bucket before was read from history/runs")
        cells, sources = period.before_cells(folder.study, [november], bounds, "month", from_runs, folder.holds_run)
        self.assertEqual((cells, sources), ({"brand": old}, {"brand": {"period": "2026-11-30", "read": "period file"}}))
        self.assertEqual(period.before_lines(sources), [
            "Bucket before of brand read from the period file of 2026-11-30: its counts follow the version that wrote "
            "it."])

    def test_a_bucket_before_whose_runs_are_all_there_is_read_from_them_and_tells_nothing(self):
        first_two_reports(self)
        folder = Study(self.study)
        november = self.tamper() and load_json(self.study / "history/periods/2026-11-30.json")
        bounds = period.buckets("2026-12-31", "month")[1]
        cells, sources = period.before_cells(folder.study, [november], bounds, "month", lambda _: {"brand": ["runs"]},
                                             folder.holds_run)
        self.assertEqual((cells, sources), ({"brand": ["runs"]}, {"brand": {"period": "2026-11-30", "read": "runs"}}))
        self.assertEqual(period.before_lines(sources), [])


class GoldenRecordTest(unittest.TestCase):

    def golden(self, name):
        return json.loads(golden_file(name).read_text(encoding="utf-8"))["periods"]

    def test_the_model_replaced_golden_expects_only_the_model_both_months_hold_in_common(self):
        second = self.golden("model-replaced")[DATES[1]]
        models = {c["model"] for c in second["record.brand.common"]}
        self.assertEqual(models, {GEM})
        self.assertNotIn(GPT_NEXT, models)
        self.assertNotEqual(second["record.brand.figures"], ABSENT)

    def test_the_rubric_edited_golden_leaves_the_edited_question_out_of_the_common_cells(self):
        second = self.golden("rubric-edited")[DATES[1]]
        questions = {c["question"] for c in second["record.brand.common"]}
        self.assertEqual(questions, {"salute-1", "prezzo-1"})
        self.assertEqual(second["record.brand.before.period"], DATES[0])

    def test_every_golden_period_is_a_calendar_month(self):
        for path in sorted(golden_file("x").parent.glob("*.json")):
            for date, values in json.loads(path.read_text(encoding="utf-8"))["periods"].items():
                self.assertEqual(values["bucket"]["size"], "month", path.name)
                self.assertTrue(values["bucket"]["start"].endswith("-01T00:00:00Z"), path.name)


class HalvesGoneTest(unittest.TestCase):

    def test_the_halves_are_gone_from_the_code_and_the_playbooks(self):
        self.assertFalse(hasattr(period, "_halves"))
        self.assertFalse(hasattr(period, "HALVES_DAYS"))
        skill = REPO / "skills" / "sentl-monitor"
        texts = [p for p in skill.rglob("*") if p.suffix in (".py", ".md") and p.is_file()]
        for path in texts + [REPO / "README.md", REPO / "ARCHITECTURE.md"]:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(?i)\bhalves\b|\bHALVES_DAYS\b|first half|second half", text), path.name)


if __name__ == "__main__":
    unittest.main()


class OpenRunInBucketTest(BucketCase, unittest.TestCase):
    """A bucket is built once; a run started in it and still open would be lost, so the period waits for it."""

    def setUp(self):
        super().setUp()
        self.adopt_market(rows(), at="2026-01-01T00:00:00Z")

    def listed(self, *runs):
        self.save("runs-601.json", listing(list(runs), 601))

    def pending(self):
        return self.cli("pending", "--study", self.study, "--date", "2026-04-01", check=0).stdout

    def fetch(self):
        out = self.cli("runs", "--study", self.study, "--project", "market", "--saved", self.study / "inbox/runs-601.json",
                       "--date", "2026-04-01", check=0).stdout
        return [l for l in out.splitlines() if l.startswith("Fetch:")][0], out

    def test_an_open_run_of_the_bucket_holds_the_period_back(self):
        self.listed((9501, "completed", "2026-03-10T06:00:00Z"), (9502, "judging", "2026-03-31T00:30:00Z"))
        said = self.pending()
        self.assertTrue(said.startswith("nothing_new"), said)
        self.assertIn("1 run started in the month 2026-03, 2026-03-01 to 2026-03-31 not final yet: the period waits for them",
                      said)
        fetch, out = self.fetch()
        self.assertEqual(fetch, "Fetch: none")
        self.assertIn("1 run(s) started in the month 2026-03, 2026-03-01 to 2026-03-31 not final yet: the period of "
                      "2026-04-01 waits for them; read the listing again later", out)

    def test_once_the_run_completes_both_runs_are_fetched(self):
        self.listed((9501, "completed", "2026-03-10T06:00:00Z"), (9502, "completed", "2026-03-31T00:30:00Z"))
        self.assertIn("build the period of 2026-04-01", self.pending())
        self.assertEqual(self.fetch()[0], "Fetch: 9501 9502")

    def test_an_open_run_started_after_the_bucket_does_not_block_it(self):
        self.listed((9501, "completed", "2026-03-10T06:00:00Z"), (9502, "running", "2026-04-01T00:30:00Z"))
        self.assertIn("build the period of 2026-04-01", self.pending())
        self.assertEqual(self.fetch()[0], "Fetch: 9501")
