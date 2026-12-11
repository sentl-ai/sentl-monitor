"""M45: each run keeps what it measured (the judge's report, the models and rounds that answered), a run that ended
with no results is recorded, a change of schedule or activation is recorded without a new baseline, and a period says
which runs it lacks."""

import json
import unittest
from pathlib import Path

from fixtures import GEM, GPT, StudyCase, listing, project, run, weekly
from sentlmon import compare
from test_pack import PackCase, entries

ADOPTED = "2026-09-30T12:00:00Z"
STALL = "No queue worker processed this run before the queued timeout."
# Thursdays of October 2026; the run of the third, 2026-W42, stalled.
THURSDAYS = weekly("2026-10-01", 5)


def ended(run_id, status="stalled", started=THURSDAYS[2], error=STALL, finished=None):
    """The results of a run that ended with none, as get-run-results-tool returns them."""
    return {"run": {"id": run_id, "project_id": 501, "status": status, "started_at": started,
                    "finished_at": finished, "error": error}}


def scheduled(schedule="weekly", active=True):
    data = project()
    data["project"].update(schedule_frequency=schedule, is_active=active)
    return data


class JudgeReportTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.adopt(at=ADOPTED)

    def test_an_answer_keeps_the_judges_report_and_one_without_has_no_such_key(self):
        said = "The answer states the sugar content and cites the maker's page."
        self.ingest(run(judge_report={("salute-1", GPT): said}))
        by = {(r["question"], r["model"]): r for r in self.read_run("brand", 9001)["responses"]}
        self.assertEqual(by[("salute-1", GPT)]["judge_report"], said)
        self.assertNotIn("judge_report", by[("salute-1", GEM)])

    def test_a_null_report_is_left_out_and_a_report_that_is_not_a_text_is_refused(self):
        self.ingest(run(judge_report={("salute-1", GPT): None}))
        self.assertTrue(all("judge_report" not in r for r in self.read_run("brand", 9001)["responses"]))
        proc = self.ingest(run(run_id=9002, judge_report={("salute-1", GPT): {"score": 4}}), check=5)
        self.assertIn("judge_report", proc.stdout + proc.stderr)


class ObservedTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.adopt(at=ADOPTED)

    def test_observed_lists_the_models_that_answered_and_the_highest_round(self):
        self.ingest(run(started=THURSDAYS[1], models=[GPT], rounds=3, numbered=True))
        snap = self.read_run("brand", 9001)
        self.assertEqual(snap["plan"]["models"], [GPT, GEM])
        self.assertEqual(snap["plan"]["rounds"], 1)
        self.assertEqual(snap["observed"], {"models": [GPT], "rounds": 3})

    def test_observed_rounds_is_null_when_no_answer_carries_a_round(self):
        self.ingest(run(started=THURSDAYS[1]))
        self.assertEqual(self.read_run("brand", 9001)["observed"], {"models": sorted([GPT, GEM]), "rounds": None})

    def test_a_model_whose_every_answer_is_empty_did_not_answer(self):
        data = run(started=THURSDAYS[1])
        for r in data["run"]["responses"]:
            if r["model_id"] == GEM:
                r.update(answer=None, judge_score=None)
        self.ingest(data)
        self.assertEqual(self.read_run("brand", 9001)["observed"]["models"], [GPT])


class EndedRunTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.adopt(at=ADOPTED)
        self.answer_operator()

    def test_a_stalled_run_is_recorded_once_and_writes_no_run_file(self):
        proc = self.ingest(ended(9103))
        self.assertIn("9103", proc.stdout)
        self.assertIn("stalled", proc.stdout)
        self.assertIn(STALL, proc.stdout)
        self.assertFalse((self.study / "history/runs/brand/9103.json.gz").exists())
        expected = [{"run_id": 9103, "project": "brand", "status": "stalled", "started_at": THURSDAYS[2],
                     "error": STALL}]
        self.assertEqual(self.read("history/ended.json")["runs"], expected)
        again = self.ingest(ended(9103))
        self.assertIn("already recorded", again.stdout)
        self.assertEqual(self.read("history/ended.json")["runs"], expected)

    def test_a_failed_run_keeps_its_finish_time(self):
        self.ingest(ended(9104, status="failed", error="The judge failed.", finished="2026-10-15T07:00:00Z"))
        [entry] = self.read("history/ended.json")["runs"]
        self.assertEqual((entry["status"], entry["finished_at"], entry["error"]),
                         ("failed", "2026-10-15T07:00:00Z", "The judge failed."))

    def test_runs_names_the_ended_runs_of_the_window_still_to_record(self):
        rows = [(9105, "completed", THURSDAYS[3]), (9103, "stalled", THURSDAYS[2])]
        saved = self.save("runs.json", listing(rows))
        args = ("runs", "--study", self.study, "--project", "brand", "--saved", saved, "--date", "2026-10-31")
        self.assertIn("Record: 9103", self.cli(*args, check=0).stdout)
        self.ingest(ended(9103))
        self.assertNotIn("Record:", self.cli(*args, check=0).stdout)


class ScheduleChangeTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.adopt(at=ADOPTED)

    def test_a_schedule_change_is_recorded_and_starts_no_new_baseline(self):
        proc = self.detect(scheduled(schedule="daily"), "2026-10-20T12:00:00Z")
        version = self.read("history/versions/brand-002.json")
        self.assertEqual(version["changes"], [{"change": "schedule", "from": "weekly", "to": "daily"}])
        self.assertEqual(version["settings"]["schedule"], "daily")
        self.assertIn("schedule weekly → daily", proc.stdout)
        history = compare._History([self.read("history/versions/brand-001.json"), version])
        self.assertEqual(history.blocked(1, 2), {})

    def test_an_activation_change_is_recorded_and_starts_no_new_baseline(self):
        self.detect(scheduled(active=False), "2026-10-20T12:00:00Z")
        version = self.read("history/versions/brand-002.json")
        self.assertEqual(version["changes"], [{"change": "active", "from": True, "to": False}])
        history = compare._History([self.read("history/versions/brand-001.json"), version])
        self.assertEqual(history.blocked(1, 2), {})

    def series(self, schedule_change):
        """Weekly runs from September to November, built into the first report of 2026-11-30; with `schedule_change`,
        the schedule turns daily in Sentl on 2026-10-20, between two runs."""
        self.answer_operator()
        lower = {("salute-1", GPT): ("Avenello contiene zuccheri.", 2, "negative", ["https://salute.example/zuccheri"])}
        detected = not schedule_change
        for n, started in enumerate(weekly("2026-09-03", 13)):
            if not detected and started > "2026-10-20":
                self.detect(scheduled(schedule="daily"), "2026-10-20T12:00:00Z")
                detected = True
            self.ingest(run(run_id=9100 + n, started=started, overrides=lower if started > "2026-11" else None),
                        name=f"run-{n}.json")
        self.build("2026-11-30")
        return {p.name: {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items()
                         if k in ("projects", "comparison", "runs", "excluded", "dropped", "asked")}
                for p in sorted((self.study / "history/periods").glob("*.json"))}

    def test_every_period_figure_is_the_same_across_a_schedule_change(self):
        unchanged = self.series(False)
        self.study = Path(self._tmp.name) / "changed"
        (self.study / "inbox").mkdir(parents=True)
        self.adopt(at=ADOPTED)
        changed = self.series(True)
        self.assertTrue((self.study / "history/versions/brand-002.json").exists())
        self.assertEqual(sorted(changed), sorted(unchanged))
        self.assertGreater(len(changed), 1)
        for name in unchanged:
            self.assertEqual(changed[name], unchanged[name], name)


class HealthTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.adopt(at=ADOPTED)
        self.answer_operator()

    def thursdays(self, count=5):
        """The first `count` October runs, the one of 2026-W42 stalled."""
        for n, started in enumerate(THURSDAYS[:count]):
            if started == THURSDAYS[2]:
                self.ingest(ended(9101 + n, started=started), name=f"ended-{n}.json")
            else:
                self.ingest(run(run_id=9101 + n, started=started), name=f"run-{n}.json")

    def test_a_period_names_its_completed_runs_the_stalled_run_and_the_week_without_a_run(self):
        self.thursdays()
        proc = self.build("2026-10-31")
        health = self.period_file("2026-10-31")["health"]["brand"]
        self.assertEqual(health, {
            "completed": 4,
            "ended": [{"run_id": 9103, "status": "stalled", "started_at": THURSDAYS[2], "error": STALL}],
            "weeks_without_run": ["2026-W42"], "schedule": "weekly"})
        line = next(ln for ln in proc.stdout.splitlines() if ln.startswith("Health of brand"))
        for said in ("4 completed runs", "run 9103", "stalled", "2026-W42"):
            self.assertIn(said, line)

    def test_the_week_still_open_at_the_end_of_the_period_is_not_counted(self):
        # 2026-W44 runs from 26 October to 1 November, so it is still open when October ends.
        self.thursdays(count=4)
        self.build("2026-10-31")
        self.assertEqual(self.period_file("2026-10-31")["health"]["brand"]["weeks_without_run"], ["2026-W42"])

    def test_weeks_are_not_checked_on_a_schedule_other_than_daily_or_weekly(self):
        self.thursdays()
        self.detect(scheduled(schedule="monthly"), "2026-10-30T12:00:00Z")
        proc = self.build("2026-10-31")
        health = self.period_file("2026-10-31")["health"]["brand"]
        self.assertEqual((health["weeks_without_run"], health["schedule"]), ([], "monthly"))
        self.assertIn("monthly", next(ln for ln in proc.stdout.splitlines() if ln.startswith("Health of brand")))

    def test_an_ended_run_outside_the_window_is_not_named(self):
        self.thursdays()
        self.ingest(ended(9099, started="2026-09-24T06:00:00Z"), name="ended-early.json")
        self.build("2026-10-31")
        self.assertEqual([e["run_id"] for e in self.period_file("2026-10-31")["health"]["brand"]["ended"]], [9103])


class LateProjectHealthTest(StudyCase, unittest.TestCase):

    def test_no_week_before_the_project_existed_is_counted(self):
        # Adopted on 14 October, its first run on the 15th: 2026-W40 and W41 hold no run because it did not exist.
        self.adopt(at="2026-10-14T12:00:00Z")
        self.answer_operator()
        for n, started in enumerate(THURSDAYS[2:]):
            self.ingest(run(run_id=9201 + n, started=started), name=f"run-{n}.json")
        self.build("2026-10-31")
        self.assertEqual(self.period_file("2026-10-31")["health"]["brand"]["weeks_without_run"], [])


class PackEndedTest(PackCase, unittest.TestCase):

    def test_the_ended_runs_travel_with_a_slim_pack_and_a_full_one(self):
        self.adopt(at=ADOPTED)
        self.answer_operator()
        self.ingest(run(started=THURSDAYS[0]))
        self.ingest(ended(9103), name="ended.json")
        for extra in ((), ("--full",)):
            out = self.tmp / f"pack{len(extra)}.zip"
            self.pack("--out", out, *extra)
            self.assertIn("history/ended.json", entries(out))
            restored = self.tmp / f"restored{len(extra)}"
            self.unpack(out, restored)
            self.assertEqual(json.loads((restored / "history/ended.json").read_text(encoding="utf-8")),
                             self.read("history/ended.json"))


if __name__ == "__main__":
    unittest.main()
