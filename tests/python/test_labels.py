"""M49: a change between two buckets is labelled from run-level Welch intervals against a margin, with the
Benjamini–Hochberg test over the headlines of one period. The expected values below are computed by hand."""

import math
import unittest

import fixtures  # noqa: F401  (puts the skill's scripts on sys.path)
from sentlmon import labels
from sentlmon.common import Refused

BEFORE = [3.0, 3.2, 3.1, 3.3]
# Each side: mean m ± 0.15 and ± 0.05, sample variance 0.05 / 3, so se = sqrt(2 × 0.05 / 12) = 0.0912871 and the
# Welch–Satterthwaite degrees of freedom are 6: the half-width is 2.447 × 0.0912871 = 0.2233796.
HALF = 2.447 * math.sqrt(0.05 / 12 * 2)


def shifted(by):
    return [v + by for v in BEFORE]


class QuantileTest(unittest.TestCase):

    def test_the_table_gives_its_own_degrees_of_freedom(self):
        self.assertEqual(labels.t95(6), 2.447)
        self.assertEqual(labels.t95(30), 2.042)
        self.assertEqual(labels.t95(math.inf), 1.960)

    def test_between_two_entries_the_quantile_is_linear_in_one_over_df(self):
        # 1/6.5 lies 0.5385 of the way from 1/6 to 1/7.
        self.assertAlmostEqual(labels.t95(6.5), 2.447 + (2.365 - 2.447) * (1 / 6.5 - 1 / 6) / (1 / 7 - 1 / 6), places=9)
        # 1/200 lies 0.4 of the way from 1/120 to 0.
        self.assertAlmostEqual(labels.t95(200), 1.972, places=9)
        self.assertAlmostEqual(labels.t95(50), 2.021 + (2.000 - 2.021) * (1 / 50 - 1 / 40) / (1 / 60 - 1 / 40), places=9)

    def test_under_one_degree_of_freedom_reads_one(self):
        self.assertEqual(labels.t95(0.4), 12.706)

    def test_the_p_value_at_the_quantile_is_five_percent(self):
        for df in (2, 6, 10, 30):
            with self.subTest(df=df):
                self.assertAlmostEqual(labels.t_pvalue(labels.t95(df), df), 0.05, places=3)
        self.assertEqual(labels.t_pvalue(0.0, 6), 1.0)
        self.assertLess(labels.t_pvalue(8.7636, 6), 0.001)


class IntervalTest(unittest.TestCase):

    def test_welch_on_fixed_run_values(self):
        effect, low, high, p = labels.welch(BEFORE, shifted(0.8))
        self.assertAlmostEqual(effect, 0.8, places=9)
        self.assertAlmostEqual(low, 0.8 - HALF, places=6)
        self.assertAlmostEqual(high, 0.8 + HALF, places=6)
        self.assertAlmostEqual(low, 0.5766204, places=6)
        self.assertLess(p, 0.001)

    def test_unequal_variances_take_welch_satterthwaite_degrees_of_freedom(self):
        before, now = [3.0, 3.0, 3.0, 3.4], [3.0, 3.6, 3.0, 3.6, 3.0]
        a = sum((x - 3.1) ** 2 for x in before) / 3 / 4
        b = sum((x - 3.24) ** 2 for x in now) / 4 / 5
        df = (a + b) ** 2 / (a * a / 3 + b * b / 4)
        effect, low, high, _ = labels.welch(before, now)
        self.assertAlmostEqual(effect, 0.14, places=9)
        self.assertAlmostEqual(high - effect, labels.t95(df) * math.sqrt(a + b), places=9)

    def test_no_variance_on_either_side_gives_the_effect_as_its_interval(self):
        self.assertEqual(labels.welch([0.5] * 4, [0.8] * 5)[1:3], (0.30000000000000004, 0.30000000000000004))
        self.assertEqual(labels.welch([0.5] * 4, [0.8] * 5)[3], 0.0)
        self.assertEqual(labels.welch([0.5] * 4, [0.5] * 5)[3], 1.0)


class LabelTest(unittest.TestCase):

    def headline(self, by, margin=0.3):
        return labels.headline(BEFORE, shifted(by), margin)

    def test_an_interval_beyond_the_margin_is_changed(self):
        h = self.headline(0.8)
        self.assertEqual((h["label"], h["provisional"], h["runs"]), ("changed", False, {"before": 4, "now": 4}))
        self.assertAlmostEqual(h["low"], 0.5766204, places=6)

    def test_each_side_s_mean_of_run_values_is_kept(self):
        h = self.headline(0.8)
        self.assertEqual((h["before"], h["now"]), (3.15, 3.95))

    def test_an_interval_beyond_minus_the_margin_is_changed(self):
        self.assertEqual(self.headline(-0.8)["label"], "changed")

    def test_an_interval_within_the_margin_is_stable(self):
        # 0.05 ± 0.2234 is −0.1734 to 0.2734.
        h = self.headline(0.05)
        self.assertEqual(h["label"], "stable")
        self.assertAlmostEqual(h["high"], 0.05 + HALF, places=6)

    def test_an_interval_across_the_margin_cannot_tell(self):
        # 0.1 ± 0.2234 is −0.1234 to 0.3234.
        self.assertEqual(self.headline(0.1)["label"], "cannot tell")

    def test_the_margin_bounds_are_inclusive_for_stable_and_exclusive_for_changed(self):
        self.assertEqual(labels.label(-0.3, 0.3, 0.3), "stable")
        self.assertEqual(labels.label(0.3, 0.5, 0.3), "cannot tell")
        self.assertEqual(labels.label(0.30001, 0.5, 0.3), "changed")

    def test_a_share_without_variance_is_labelled_on_its_effect(self):
        h = labels.headline([0.5] * 4, [0.8] * 5, 0.10)
        self.assertEqual((h["label"], h["p"]), ("changed", 0.0))

    def test_three_runs_or_fewer_on_either_side_is_provisional(self):
        for before, now in ((BEFORE[:3], shifted(0.8)), (BEFORE, shifted(0.8)[:3]), ([3.0], [4.0])):
            with self.subTest(before=before, now=now):
                h = labels.headline(before, now, 0.3)
                self.assertTrue(h["provisional"])
                self.assertEqual((h["low"], h["high"], h["label"], h["p"]), (None, None, None, None))
                self.assertAlmostEqual(h["effect"], sum(now) / len(now) - sum(before) / len(before), places=9)

    def test_a_side_with_no_run_gives_no_headline(self):
        self.assertIsNone(labels.headline([], [3.0, 3.1, 3.2, 3.3], 0.3))


class BenjaminiHochbergTest(unittest.TestCase):

    def test_the_adjusted_values_by_hand(self):
        q = labels.bh([0.01, 0.04, 0.03, 0.20])
        for got, expected in zip(q, [0.04, 0.16 / 3, 0.16 / 3, 0.20]):
            self.assertAlmostEqual(got, expected, places=12)

    def test_a_change_the_test_does_not_hold_cannot_tell(self):
        # The interval, 0.02 to 0.467, lies beyond a margin of 0.01 with p < 0.05, but three headlines with no difference
        # beside it give q = 4p > 0.1.
        changed = labels.headline(BEFORE, shifted(HALF + 0.02), 0.01)
        self.assertEqual(changed["label"], "changed")
        self.assertGreater(changed["p"], 0.026)
        family = [changed] + [labels.headline(BEFORE, BEFORE, 0.3) for _ in range(3)]
        labels.adjust(family)
        self.assertAlmostEqual(changed["q"], changed["p"] * 4, places=9)
        self.assertEqual(changed["label"], "cannot tell")
        self.assertTrue(all(h["q"] == 1.0 for h in family[1:]))

    def test_a_change_the_test_holds_stays_changed_and_stable_does_not_depend_on_it(self):
        family = [labels.headline(BEFORE, shifted(0.8), 0.3), labels.headline(BEFORE, shifted(0.05), 0.3)]
        labels.adjust(family)
        self.assertEqual([h["label"] for h in family], ["changed", "stable"])
        self.assertLessEqual(family[0]["q"], labels.FDR)
        self.assertGreater(family[1]["q"], labels.FDR)

    def test_a_provisional_headline_is_left_out_of_the_family(self):
        provisional = labels.headline([3.0], [4.0], 0.3)
        family = [provisional, labels.headline(BEFORE, shifted(0.8), 0.3)]
        labels.adjust(family)
        self.assertIsNone(provisional["q"])
        self.assertAlmostEqual(family[1]["q"], family[1]["p"], places=9)


def row(run, mean=None, judged=0, answers=0, present=0, favourable=0, **facts):
    return {"run": run, "answers": answers, "judged": judged, "mean": mean, "present": present, "favourable": favourable,
            **facts}


def cell(model, question, rows):
    return {"model": model, "question": question, "criteria": "h", "runs": rows}


ASKED = [{"key": "salute", "questions": [{"key": "q1"}, {"key": "q2"}]}, {"key": "prezzo", "questions": [{"key": "q3"}]}]


def record(before_runs, now_runs, extra_cell=False):
    """A record of two models on three questions, every run answering every cell with two rounds: q1 and q3 score 3 in
    every run of both buckets; q2 scores `x` by model a and `x` by model b in each run."""
    def cells(values, first):
        out = []
        for q in ("q1", "q2", "q3"):
            for m in ("a", "b"):
                rows = [row(first + i, mean=v if q == "q2" else 3.0, judged=2, answers=2, present=2 if q == "q1" else 1,
                            favourable=2 if (q == "q2" and v >= 4) else 0) for i, v in enumerate(values)]
                out.append(cell(m, q, rows))
        return out
    now = cells(now_runs, 100)
    if extra_cell:
        now.append(cell("c", "q1", [row(100, mean=5.0, judged=1, answers=1, present=1, favourable=1)]))
    rec = {"bucket": {"cells": now}, "before": {"cells": cells(before_runs, 1)},
           "common": [{"model": m, "question": q, "criteria": "h"} for q in ("q1", "q2", "q3") for m in ("a", "b")]}
    return rec


class RecordTest(unittest.TestCase):

    def labelled(self, before, now, **kw):
        rec = record(before, now, **kw)
        labels.label_records({"brand": rec}, {"brand": ASKED}, labels.MARGINS)
        return rec

    def test_a_run_value_is_the_equal_weight_mean_over_the_cells_it_answered(self):
        rec = record([2.0, 4.0], [4.0])
        self.assertEqual(labels.run_values(rec["before"]["cells"], "mean"), [(3 * 4 + 2 * 2) / 6, (3 * 4 + 4 * 2) / 6])
        self.assertEqual(labels.run_values(rec["before"]["cells"], "presence"), [(1 + 0.5 + 0.5) / 3] * 2)
        cells = [cell("a", "q1", [row(1, mean=4.0, judged=3, answers=3), row(2, mean=2.0, judged=1, answers=1)]),
                 cell("b", "q1", [row(1, mean=2.0, judged=1, answers=1)])]
        self.assertEqual(labels.run_values(cells, "mean"), [3.0, 2.0])

    def test_headlines_are_the_project_metrics_and_each_dimension_s_mean(self):
        rec = self.labelled([3.0, 3.0, 3.0, 3.0], [3.0, 3.0, 3.0, 3.0, 3.0])
        self.assertEqual(sorted(rec["headlines"]["project"]), ["favourable", "mean", "presence"])
        self.assertEqual({d: sorted(h) for d, h in rec["headlines"]["dimensions"].items()},
                         {"salute": ["mean"], "prezzo": ["mean"]})
        self.assertEqual(rec["headlines"]["project"]["mean"]["label"], "stable")

    def test_a_cell_only_one_bucket_holds_counts_in_no_headline(self):
        rec = self.labelled([3.0] * 4, [3.0] * 5, extra_cell=True)
        self.assertEqual(rec["headlines"]["project"]["mean"]["effect"], 0.0)

    def test_the_screen_ranks_cells_by_effect_and_labels_none(self):
        rec = self.labelled([2.0, 2.5, 2.0, 2.5], [4.0, 4.5, 4.0, 4.5, 4.0])
        screen = rec["screen"]["mean"]
        self.assertEqual([(r["question"], r["model"]) for r in screen[:2]], [("q2", "a"), ("q2", "b")])
        self.assertEqual([r["effect"] for r in screen[2:]], [0.0] * 4)
        self.assertAlmostEqual(screen[0]["effect"], 4.2 - 2.25, places=9)
        self.assertEqual(screen[0]["runs"], {"before": 4, "now": 5})
        self.assertIsNotNone(screen[0]["low"])
        for metric, rows in rec["screen"].items():
            for r in rows:
                self.assertFalse({"label", "q", "p", "provisional"} & set(r), r)

    def test_bh_adjusts_the_headline_family_only(self):
        rec = self.labelled([2.0, 2.5, 2.0, 2.5], [4.0, 4.5, 4.0, 4.5, 4.0])
        family = labels.headlines_of(rec)
        self.assertEqual(len(family), 5)
        ps = [h["p"] for h in family]
        for h, q in zip(family, labels.bh(ps)):
            self.assertAlmostEqual(h["q"], q, places=9)

    def test_no_common_cell_gives_no_headline_and_no_screen(self):
        rec = {"bucket": {"cells": []}, "before": {"cells": []}, "common": []}
        labels.label_records({"brand": rec}, {"brand": ASKED}, labels.MARGINS)
        self.assertEqual((rec["headlines"], rec["screen"]), (None, None))


class MarginsTest(unittest.TestCase):

    def test_defaults_when_absent_and_the_study_s_values_otherwise(self):
        self.assertEqual(labels.margins({}), {"mean": 0.3, "share": 0.10})
        self.assertEqual(labels.margins({"margins": {"mean": 0.5}}), {"mean": 0.5, "share": 0.10})

    def test_a_non_positive_or_unknown_margin_is_refused(self):
        for given in ({"mean": 0}, {"share": -0.1}, {"mean": "0.3"}, {"mean": True}, {"score": 0.3}, [0.3]):
            with self.subTest(given=given):
                self.assertTrue(labels.margin_problems({"margins": given}))
                with self.assertRaises(Refused):
                    labels.margins({"margins": given})


if __name__ == "__main__":
    unittest.main()
