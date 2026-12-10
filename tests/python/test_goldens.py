"""M46: golden studies. Each case drives a fictional study's weekly runs through adopt, detect, ingest, period and
check, with one known change from week 7, and the two period files it writes must hold what tests/goldens/<case>.json
records. `python3 tests/python/goldens.py --write <case>` writes a golden file again, on purpose."""

import json
import tempfile
import unittest

import goldens


class GoldenCase(unittest.TestCase):

    def check(self, name):
        path = goldens.golden_file(name)
        self.assertTrue(path.is_file(), f"{path.name} is missing: write it with goldens.py --write {name}")
        expected = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(expected["case"], name)
        with tempfile.TemporaryDirectory() as tmp:
            got = goldens.extract(name, goldens.build(name, tmp))
        self.assertEqual({d: sorted(p) for d, p in expected["periods"].items()}, {d: sorted(p) for d, p in got.items()},
                         "the file and the case list different paths: write the file again")
        for date in goldens.DATES:
            for path_, value in expected["periods"][date].items():
                with self.subTest(date=date, path=path_):
                    self.assertEqual(got[date][path_], value)

    def test_model_replaced(self):
        self.check("model-replaced")

    def test_rubric_edited(self):
        self.check("rubric-edited")

    def test_stalled_week(self):
        self.check("stalled-week")

    def test_one_run_first_period(self):
        self.check("one-run-first-period")

    def test_fact_turning_wrong(self):
        self.check("fact-turning-wrong")

    def test_namesake_rising(self):
        self.check("namesake-rising")

    def test_source_one_week(self):
        self.check("source-one-week")


class PickTest(unittest.TestCase):

    def test_a_dotted_path_reads_keys_list_indices_and_bracketed_keys(self):
        data = {"a": {"b": [{"c": 1}, {"c": 2}]}, "domains": {"rivista.example": 2}}
        self.assertEqual(goldens.pick(data, "a.b.1.c"), 2)
        self.assertEqual(goldens.pick(data, "domains.[rivista.example]"), 2)

    def test_a_missing_path_is_absent_and_null_stays_null(self):
        data = {"a": {"b": None}, "l": [1]}
        self.assertEqual(goldens.pick(data, "a.b"), None)
        for path in ("a.c", "a.b.c", "l.1", "l.x"):
            self.assertEqual(goldens.pick(data, path), goldens.ABSENT, path)


if __name__ == "__main__":
    unittest.main()
