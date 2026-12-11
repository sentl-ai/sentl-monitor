"""M46: tests/heldout/run.py copies each study folder found under --studies into --out, builds its chain of periods
again at the dates of its reports, and writes a summary; the source folders stay byte-identical."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import goldens
from fixtures import GEM, GPT

RUNNER = Path(__file__).resolve().parents[1] / "heldout" / "run.py"


def tree(root):
    """{relative path: sha256} of every file under `root`, and every folder with None."""
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            for p in sorted(root.rglob("*"))}


class HeldOutTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.studies, self.out = root / "studies", root / "out"
        goldens.Series(self.studies, goldens.CASES["stalled-week"], folder="stalled").build_all()
        goldens.Series(self.studies, goldens.CASES["fact-turning-wrong"], folder="fact").build_all()
        (self.studies / "notes").mkdir()
        (self.studies / "notes" / "readme.txt").write_text("not a study", encoding="utf-8")
        # An entry an earlier version wrote: its period read the first run only. The chain is rebuilt, so the second
        # period still holds December's runs from week 7.
        reports = self.studies / "fact" / "history" / "reports.json"
        entries = json.loads(reports.read_text(encoding="utf-8"))
        entries[0]["runs"] = {"brand": [goldens.run_id(1)]}
        reports.write_text(json.dumps(entries), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def runner(self, *args):
        return subprocess.run([sys.executable, str(RUNNER), "--studies", str(self.studies), "--out", str(self.out), *args],
                              capture_output=True, text=True, timeout=120)

    def test_the_sources_stay_byte_identical_and_the_summary_reads_each_date(self):
        before = tree(self.studies)
        proc = self.runner()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(tree(self.studies), before)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["fact", "stalled", "summary.json", "summary.md"])
        summary = json.loads((self.out / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(summary["studies"]), ["fact", "stalled"])

        first, second = summary["studies"]["stalled"]["dates"]
        self.assertEqual([first["date"], second["date"]], list(goldens.DATES))
        self.assertEqual((first["exit"], first["refused"], first["compared_with"]), (0, None, "2026-10-31"))
        self.assertEqual(first["health"]["brand"]["ended"][0]["run_id"], goldens.run_id(5))
        self.assertEqual(first["health"]["brand"]["weeks_without_run"], ["2026-W47"])
        self.assertTrue(any(line.startswith("Health of brand") for line in first["printed"]))
        self.assertEqual(first["basis"]["brand"]["models"], [GPT, GEM])
        # November holds 3 runs of the stalled study: every headline is provisional and none is labelled.
        self.assertTrue(first["labelled"])
        self.assertEqual({(h["provisional"], h["label"]) for h in first["labelled"]}, {(True, None)})

        first, second = summary["studies"]["fact"]["dates"]
        self.assertEqual((second["compared_with"], second["runs"]), ("2026-11-30", {"brand": 5}))
        self.assertIn("prezzo-1", second["basis"]["brand"]["questions"])
        changed = [(h["project"], h.get("dimension"), h["metric"], h["before"], h["now"]) for h in second["labelled"]
                   if h["label"] == "changed"]
        self.assertEqual(changed, [("brand", None, "current", 1.0, 0.5)])
        entries = json.loads((self.out / "fact" / "history" / "reports.json").read_text(encoding="utf-8"))
        self.assertEqual([e["runs"]["brand"][0] for e in entries], [goldens.run_id(3), goldens.run_id(7)])

        text = (self.out / "summary.md").read_text(encoding="utf-8")
        for said in ("## fact", "## stalled", *goldens.DATES, "2026-W47", "brand current 1 → 0.5", "Record of brand"):
            self.assertIn(said, text)

    def test_a_refused_period_is_recorded_and_the_chain_goes_on(self):
        reports = self.studies / "stalled" / "history" / "reports.json"
        entries = json.loads(reports.read_text(encoding="utf-8"))
        reports.write_text(json.dumps([{**entries[0], "date": "2026-08-01"}, *entries]), encoding="utf-8")
        proc = self.runner()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        dates = json.loads((self.out / "summary.json").read_text(encoding="utf-8"))["studies"]["stalled"]["dates"]
        self.assertEqual([d["date"] for d in dates], ["2026-08-01", *goldens.DATES])
        self.assertEqual(dates[0]["exit"], 4)
        self.assertIn("no run in the period", dates[0]["refused"])
        self.assertEqual((dates[1]["exit"], dates[1]["compared_with"]), (0, "2026-10-31"))

    def test_an_out_folder_under_the_studies_or_holding_a_copy_is_refused(self):
        before = tree(self.studies)
        proc = subprocess.run([sys.executable, str(RUNNER), "--studies", str(self.studies),
                               "--out", str(self.studies / "out")], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(tree(self.studies), before)
        (self.out / "fact").mkdir(parents=True)
        proc = self.runner()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("fact", proc.stderr)
        self.assertEqual([p.name for p in self.out.iterdir()], ["fact"])


if __name__ == "__main__":
    unittest.main()
