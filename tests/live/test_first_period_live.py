"""Live tier for a first report: its period covers a whole calendar bucket, holds a record for the project, compares
with the bucket before it when earlier runs were ingested, and its deck passes `check`.

The assistant runs the report route with read-only tools; this test verifies what it left.
Opt in with RUN_LIVE=1, SENTL_LIVE_STUDY (the study folder, outside this repository) and
SENTL_LIVE_PROJECT (the Sentl project id).
"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MONITOR = REPO / "skills" / "sentl-monitor" / "scripts" / "monitor.py"
sys.path.insert(0, str(MONITOR.parent))

from sentlmon.compare import dimension_entries  # noqa: E402


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@unittest.skipUnless(os.environ.get("RUN_LIVE") == "1" and os.environ.get("SENTL_LIVE_STUDY")
                     and os.environ.get("SENTL_LIVE_PROJECT"),
                     "set RUN_LIVE=1, SENTL_LIVE_STUDY and SENTL_LIVE_PROJECT")
class LiveFirstPeriodTest(unittest.TestCase):

    def setUp(self):
        self.study = Path(os.environ["SENTL_LIVE_STUDY"]).resolve()
        project_id = int(os.environ["SENTL_LIVE_PROJECT"])
        binding = load(self.study / "sentl.json")
        self.key = next(k for k, p in binding["projects"].items() if p["project_id"] == project_id)
        reports = self.study / "history" / "reports.json"
        self.assertTrue(reports.exists(), "no report recorded in history/reports.json")
        self.first = load(reports)[0]
        periods = self.study / "history" / "periods"
        self.periods = periods
        self.period = load(periods / f"{self.first['date']}.json")

    def test_the_study_folder_is_outside_the_repository(self):
        self.assertFalse(self.study.is_relative_to(REPO))

    def test_the_first_period_is_a_calendar_bucket_with_a_record_of_the_project(self):
        bucket = self.period["bucket"]
        self.assertIn(bucket["size"], ("week", "month", "quarter"))
        self.assertLess(bucket["start"], bucket["end"])
        record = self.period["record"][self.key]
        self.assertEqual({k: record["bucket"][k] for k in ("size", "start", "end")}, bucket)
        self.assertTrue(record["figures"] is not None or record.get("statement"), "the record has no figure and no statement")

    def test_the_first_period_compares_with_the_bucket_before_when_one_was_rebuilt(self):
        comparison = self.period["comparison"]
        previous = comparison["previous"]
        self.assertEqual(self.first["previous"], previous)
        if previous is None:
            return
        self.assertTrue(load(self.periods / f"{previous}.json")["rebuilt"])
        compared = [e for (key, _), e in dimension_entries(comparison).items() if key == self.key]
        self.assertTrue(compared, "no dimension of the project is in the comparison")
        self.assertTrue(any(e["status"] == "compared" for e in compared), "no dimension is compared with the bucket before")

    def test_the_first_deck_passes_check(self):
        self.assertIn("deck", self.first, "the first period has no deck recorded in history/reports.json")
        proc = subprocess.run([sys.executable, str(MONITOR), "check", "--study", str(self.study),
                               "--date", self.first["date"], str(self.study / self.first["deck"])],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
