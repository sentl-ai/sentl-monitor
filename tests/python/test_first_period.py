"""A first period compared with the month before it, rebuilt from the project's runs (ARCHITECTURE.md §Periods), in
the period file and in its material: each headline of the record labelled on the runs of both months, the screen of the
largest differences, the design changes, and the domain lists of five each."""

import datetime as dt
import json
import re
import unittest
from unittest import mock

import fixtures
from fixtures import CHOICE_Q, GEM, GPT, NEW, PRICE_Q, REPO, WORK_Q, StudyCase, market_project, run
from sentlmon.common import fmt_date
from sentlmon.period import episodes_behind

OLD_PRICE = ("Un litro di Avenello costa 1,90 €.", 3, ["https://prezzi.example/avena"])
OLD_PRICE_FAIR = ("Un litro di Avenello costa 1,90 €, meno di altre marche.", 4, ["https://prezzi.example/avena"])
OLD_PRICE_LOW = ("Un litro di Avenello costa 1,90 €, troppo per una bevanda.", 1, ["https://prezzi.example/avena"])
NEW_PRICE = ("Un litro di Avenello costa 2,10 €.", 5, ["https://avenello.example/prezzi", "https://listino.example/avena"])
NOT_CHOSEN = ("La migliore è Avoria, secondo il confronto.", 3, ["https://avoria.example/confronto"])
NOT_CHOSEN_WELL = ("La migliore è Avoria, ma anche altre marche sono buone.", 4, ["https://avoria.example/confronto"])
EMPLOYER = ("Avenello è un buon datore di lavoro, secondo i dipendenti.", 3, ["https://lavoro.example/avenello"])
EMPLOYER_BETTER = ("Avenello è un ottimo datore di lavoro, secondo i dipendenti.", 4,
                   ["https://lavoro.example/avenello", "https://carriere.example/avenello"])
SECTOR = ("Nel settore delle bevande vegetali il lavoro è stabile.", 3, ["https://lavoro.example/settore"])
SECTOR_BETTER = ("Nel settore delle bevande vegetali il lavoro è stabile e ben pagato.", 4,
                 ["https://lavoro.example/settore", "https://contratti.example/settore", "https://paghe.example/settore"])
REPORT = "2026-11-30"
OCTOBER, NOVEMBER = range(1, 13), range(13, 25)


def day(n):
    """Day n of a daily series from 8 October: day 24 is 31 October, day 54 is 30 November."""
    return f"{dt.date(2026, 10, 7) + dt.timedelta(days=n)}T06:00:00Z"


def series_day(n):
    """Day n of the two-month series: days 1-12 are 20 to 31 October, the month before the period; days 13-24 are 19 to
    30 November, the period of the report."""
    return f"{(dt.date(2026, 10, 19) if n <= 12 else dt.date(2026, 11, 6)) + dt.timedelta(days=n)}T06:00:00Z"


def chosen(n):
    """Avenello named first; each day's answer also cites a page of its own, cited once."""
    return ("La migliore è Avenello, prima di Avoria.", 4,
            ["https://classifica.example/2026", "https://avoria.example/confronto", f"https://voto{n}.example/scelta"])


def rows_of(n):
    """Day n's answers: October is days 1-12, November days 13-24. Acme Chat scores the price 4 on the odd days up to
    day 21, so its mean is 3.5 in October and 3.4 in November. Orbit Reason scores the price 1 on days 7-9, in October,
    and gives the current price from day 15; from day 15 it scores the choice question 4 and names Avenello on days
    20-24; in November it scores the employer question 4 and names Avenello on days 13-15."""
    gpt_price = OLD_PRICE_FAIR if n % 2 and n <= 21 else OLD_PRICE
    gem_price = NEW_PRICE if n >= 15 else OLD_PRICE_LOW if 7 <= n <= 9 else OLD_PRICE
    gem_choice = chosen(n) if n >= 20 else NOT_CHOSEN_WELL if n >= 15 else NOT_CHOSEN
    gem_work = SECTOR if n <= 12 else EMPLOYER_BETTER if n <= 15 else SECTOR_BETTER
    answers = [(PRICE_Q, GPT, gpt_price), (PRICE_Q, GEM, gem_price), (CHOICE_Q, GPT, NOT_CHOSEN),
               (CHOICE_Q, GEM, gem_choice), (WORK_Q, GPT, EMPLOYER), (WORK_Q, GEM, gem_work)]
    return [(q, m, *a) for q, m, a in answers]


class FirstPeriodCase(StudyCase):

    def history(self, days=range(1, 25), extra=()):
        """The market project adopted on 1 September, a run on each of `days`, and runs at the
        given (run id, start) pairs of `extra` with day 1's answers."""
        self.adopt_market(rows_of(1))
        for run_id, start in extra:
            self.ingest_market(run_id, start, rows_of(1))
        for n in days:
            self.ingest_market(9100 + n, series_day(n), rows_of(n))

    def edit(self, data, n, key="market"):
        """The project seen unchanged after day n's run, then edited one hour later."""
        for hour, saved in (("07", market_project()), ("08", data)):
            self.cli("detect", "--study", self.study, "--project", key, "--saved", self.save(f"edit-{hour}.json", saved),
                     check=0, at=series_day(n).replace("T06", f"T{hour}"))

    def record(self, date=REPORT):
        return self.period_file(date)["record"]["market"]

    def headlines(self, date=REPORT):
        return self.record(date)["headlines"]

    def margins(self, **given):
        study = self.read("study.json")
        study["margins"] = given
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False), encoding="utf-8")


class FirstPeriodTest(FirstPeriodCase, unittest.TestCase):

    def test_the_period_is_november_compared_with_october_rebuilt_and_neither_is_reported(self):
        self.history()
        proc = self.build(REPORT)
        self.assertEqual(self.period_file(REPORT)["runs"], {"market": [9100 + n for n in NOVEMBER]})
        october = self.period_file("2026-10-31")
        self.assertEqual((october["runs"], october["rebuilt"]), ({"market": [9100 + n for n in OCTOBER]}, True))
        p = self.period_file(REPORT)
        self.assertEqual((p["previous"], p["record"]["market"]["before"]["period"]), ("2026-10-31", "2026-10-31"))
        self.assertEqual(sorted(p.name for p in (self.study / "history/material").glob("*.md")), [f"{REPORT}.md"])
        self.assertFalse((self.study / "history/reports.json").exists())
        self.assertNotIn("first measurement", proc.stdout)
        self.assertNotRegex(proc.stdout, r"(?i)\breports?\b")

    def test_a_dimension_moving_half_a_point_every_run_is_changed_and_one_whose_interval_reaches_the_margin_is_not(self):
        # Every run of October rates the employer question 3.0 and every run of November 3.5. On the choice question the
        # November runs give 3.0 twice and 3.5 ten times: a difference of 0.42 whose interval starts below 0.3.
        self.history()
        self.build(REPORT)
        lavoro, scelta = (self.headlines()["dimensions"][d]["mean"] for d in ("lavoro", "scelta"))
        self.assertEqual((lavoro["before"], lavoro["now"], lavoro["low"], lavoro["label"]), (3.0, 3.5, 0.5, "changed"))
        self.assertEqual(lavoro["runs"], {"before": 12, "now": 12})
        self.assertAlmostEqual(scelta["effect"], 41 / 12 - 3)
        self.assertLess(scelta["low"], 0.3)
        self.assertEqual(scelta["label"], "cannot tell")

    def test_the_screen_ranks_the_cells_by_their_difference_and_labels_none(self):
        self.history()
        self.build(REPORT)
        screen = self.record()["screen"]
        top = screen["mean"][0]
        self.assertEqual((top["question"], top["model"], top["runs"]), ("prezzo-1", GEM, {"before": 12, "now": 12}))
        self.assertAlmostEqual(top["effect"], 56 / 12 - 2.5)
        self.assertFalse({"label", "q", "p"} & set(top))
        presence = [(c["question"], c["model"]) for c in screen["presence"][:2]]
        self.assertEqual(presence, [("scelta-1", GEM), ("lavoro-1", GEM)])
        self.assertAlmostEqual(screen["presence"][0]["effect"], 5 / 12)

    def test_a_fact_whose_current_share_moves_is_changed(self):
        self.history()
        self.build(REPORT)
        share = self.headlines()["project"]["current"]
        self.assertEqual(share["before"], 0.0)
        self.assertAlmostEqual(share["now"], 10 / 24)
        self.assertEqual(share["label"], "changed")
        self.assertLess(share["q"], 0.1)

    def test_the_project_mean_of_each_month_is_compared(self):
        self.history()
        self.build(REPORT)
        mean = self.headlines()["project"]["mean"]
        self.assertAlmostEqual(mean["before"], (72 / 24 + 3.0 + 3.0) / 3)
        self.assertAlmostEqual(mean["now"], (97 / 24 + 82 / 24 + 3.5) / 3)
        self.assertEqual(mean["label"], "changed")

    def test_the_new_domains_are_the_five_cited_by_most_answers_ties_broken_by_name(self):
        self.history()
        self.build(REPORT)
        p = self.period_file(REPORT)
        self.assertEqual([(d["dimension"], d["domain"], d["answers"]) for d in p["cited"]["new"]],
                         [("prezzo", "avenello.example", 10), ("prezzo", "listino.example", 10),
                          ("lavoro", "contratti.example", 9), ("lavoro", "paghe.example", 9),
                          ("scelta", "classifica.example", 5)])
        # Presence rises by 11 points, with an interval from 6 to 16: not changed at the margin of 10 points.
        self.assertEqual(self.headlines()["project"]["presence"]["label"], "cannot tell")
        self.assertEqual(p["presence_sources"], [])

    def test_a_presence_labelled_changed_lists_the_sites_behind_it_on_the_questions_whose_presence_moved(self):
        self.history()
        self.margins(share=0.05)
        self.build(REPORT)
        self.assertEqual(self.headlines()["project"]["presence"]["label"], "changed")
        moved = {e["dimension"]: e for e in self.period_file(REPORT)["presence_sources"]}
        self.assertEqual(sorted(moved), ["lavoro", "scelta"])
        self.assertEqual(moved["scelta"]["new"], [{"domain": "classifica.example", "answers": 5}]
                         + [{"domain": f"voto{n}.example", "answers": 1} for n in range(20, 24)])
        self.assertEqual(moved["lavoro"]["new"], [{"domain": "carriere.example", "answers": 3}])

    def test_the_insights_for_the_findings_read_the_period_against_the_runs_of_the_month_before(self):
        self.history()
        self.build(REPORT)
        price = self.period_file(REPORT)["projects"]["market"]["dimensions"]["prezzo"]
        scope = next(iter(price["questions"].values()))
        self.assertEqual((price["total"]["judged"], len(scope["facts"]["runs"])), (24, 12))
        self.assertEqual(sorted((e["measure"], e["first"], e["side"], e["runs"]) for e in scope["episodes"]),
                         [("current_share", "2026-11-21", "above", 10), ("mean", "2026-11-21", "above", 10)])
        choice = next(iter(self.period_file(REPORT)["projects"]["market"]["dimensions"]["scelta"]["questions"].values()))
        self.assertEqual(len(choice["presence_runs"]), 12)

    def test_with_no_run_before_the_month_the_period_is_the_first_measurement(self):
        self.history(days=NOVEMBER)
        proc = self.build(REPORT)
        p = self.period_file(REPORT)
        self.assertEqual((p["previous"], p["record"]["market"]["headlines"]), (None, None))
        self.assertIn("There is no earlier period", proc.stdout)
        self.assertIn("first measurement", (self.study / f"history/material/{REPORT}.md").read_text(encoding="utf-8"))
        self.assertFalse((self.study / "history/periods/2026-10-31.json").exists())

    def test_a_criteria_change_inside_the_period_starts_a_new_baseline_for_its_question(self):
        self.history(days=range(1, 18))
        edited = market_project()
        price = edited["project"]["dimensions"][0]["questions"][0]
        price["grading_rubric"] = {**price["grading_rubric"], "5": "Prezzo attuale con la fonte"}
        self.edit(edited, 17)
        for n in range(18, 25):
            self.ingest_market(9100 + n, series_day(n), rows_of(n))
        self.build(REPORT)
        whole = self.period_file(REPORT)["projects"]["market"]
        self.assertEqual(whole["dimensions"]["prezzo"]["total"]["received"], 7 * 2)
        p = self.period_file(REPORT)
        self.assertNotIn("prezzo-1", {c["question"] for c in p["record"]["market"]["common"]})
        self.assertNotIn("prezzo", p["record"]["market"]["headlines"]["dimensions"])
        self.assertEqual([(d["change"], d.get("since")) for d in p["design_changes"]], [("criteria", "2026-11-24")])

    def test_a_question_reworded_between_the_months_is_stated(self):
        reworded = "Quale bevanda all'avena conviene comprare oggi?"
        with mock.patch.dict(fixtures.QUESTION_DIM, {reworded: "Scelta"}):
            self.history(days=OCTOBER)
            edited = market_project()
            edited["project"]["dimensions"][1]["questions"][0]["question"] = reworded
            self.edit(edited, 12)
            for n in NOVEMBER:
                self.ingest_market(9100 + n, series_day(n),
                                   [(reworded if q == CHOICE_Q else q, *rest) for q, *rest in rows_of(n)])
            self.build(REPORT)
        [change] = self.period_file(REPORT)["design_changes"]
        self.assertEqual((change["change"], change["text"], change["previous_text"], change["since"]),
                         ("reworded", reworded, CHOICE_Q, "2026-11-19"))

    def test_a_dimension_archived_between_the_months_is_stated(self):
        self.history(days=OCTOBER)
        edited = market_project()
        edited["project"]["dimensions"][2]["archived"] = True
        self.edit(edited, 12)
        for n in NOVEMBER:
            self.ingest_market(9100 + n, series_day(n), [r for r in rows_of(n) if r[0] != WORK_Q])
        self.build(REPORT)
        self.assertEqual([(d["change"], d.get("dimension")) for d in self.period_file(REPORT)["design_changes"]],
                         [("dimension_archived", "lavoro")])

    def test_an_assistant_silent_in_the_last_run_before_any_version_is_not_said_to_stop(self):
        self.adopt_market(rows_of(1), at="2026-12-02T00:00:00Z")
        for n in range(1, 25):
            self.ingest_market(9100 + n, series_day(n), [r for r in rows_of(n) if n < 24 or r[1] != GEM])
        self.build(REPORT)
        self.assertEqual(self.period_file(REPORT)["previous"], "2026-10-31")
        self.assertEqual(self.period_file(REPORT)["design_changes"], [])

    def test_an_assistant_added_between_the_months_is_stated(self):
        self.history(days=OCTOBER)
        edited = market_project()
        edited["project"]["researcher_model_ids"].append(NEW)
        self.edit(edited, 12)
        for n in NOVEMBER:
            self.ingest_market(9100 + n, series_day(n), rows_of(n) + [(PRICE_Q, NEW, *OLD_PRICE),
                                                                      (CHOICE_Q, NEW, *NOT_CHOSEN), (WORK_Q, NEW, *EMPLOYER)])
        self.build(REPORT)
        changes = [d for d in self.period_file(REPORT)["design_changes"] if d["change"] == "models"]
        self.assertEqual([(d["added"], d["removed"], d["basis"]) for d in changes], [([NEW], [], [GPT, GEM])])


class FirstPeriodMaterialTest(FirstPeriodCase, unittest.TestCase):
    """The material of a first period compared with the month before: what the deck is written from."""

    def setUp(self):
        super().setUp()
        self.history()
        # At a margin of 5 points the rise of presence is labelled changed, and the material lists the sites behind it.
        self.margins(share=0.05)
        self.build(REPORT)
        self.material = (self.study / f"history/material/{REPORT}.md").read_text(encoding="utf-8")

    def changes(self):
        return self.material.split("## Changes since the bucket before", 1)[1]

    def notes(self, line):
        """The episode notes listed under the headline line that starts with `line`."""
        after = self.changes().split(line, 1)[1].split("\n")[1:]
        return [n for n in after[:next((i for i, n in enumerate(after) if not n.startswith("  - ")), len(after))]]

    def test_the_material_states_an_episode_s_first_date_beside_the_change_it_explains(self):
        self.assertTrue(any("2026-11-21" in n for n in self.notes("- dimension Prezzo mean rating:")))
        self.assertTrue(any("2026-11-19" in n for n in self.notes("- dimension Lavoro mean rating:")))
        self.assertEqual(self.notes("- dimension Scelta mean rating:"), [])
        self.assertTrue(any("2026-11-21" in n for n in self.notes("- project share stating a current term:")))

    def test_the_material_names_the_two_months_it_compares(self):
        self.assertIn("### Project ", self.changes())
        self.assertIn("against the month 2026-10", self.changes())

    def test_an_episode_note_is_printed_once_under_its_headline(self):
        self.assertEqual(len(self.notes("- dimension Lavoro mean rating:")), 1)

    def test_the_material_s_headline_lines_give_both_months_the_interval_and_the_label(self):
        self.assertIn("- dimension Lavoro mean rating: 3,00 before, 3,50 now, difference +0,50, 95% interval +0,50 to "
                      "+0,50, on 12 and 12 runs: changed", self.changes())
        self.assertIn("- dimension Scelta mean rating: 3,00 before, 3,42 now, difference +0,42, 95% interval +0,29 to "
                      "+0,54, on 12 and 12 runs: cannot tell", self.changes())

    def test_the_material_lists_the_largest_differences_unlabelled(self):
        screen = self.changes().split("#### The largest differences", 1)[1]
        self.assertIn("mean rating: «", screen)
        self.assertNotIn(": changed", screen.split("\n### ", 1)[0])

    def test_a_domain_cited_by_one_answer_is_written_as_one_answer(self):
        self.assertIn("voto20.example (1 answer)", self.material)
        self.assertNotRegex(self.material, r"(?<![\d])1 answers")


def plain(work):
    """One answer per question and assistant, the employer question asked only when `work`."""
    questions = [PRICE_Q, CHOICE_Q] + ([WORK_Q] if work else [])
    return [(q, m, "Avenello costa 1,90 €.", 3, ["https://prezzi.example/avena"]) for q in questions for m in (GPT, GEM)]


class AddedBeforeAdoptionTest(FirstPeriodCase, unittest.TestCase):
    """The market project adopted on 1 December, after runs that did not yet ask the employer
    question."""

    def test_a_dimension_the_rebuilt_period_never_asked_is_new_with_its_design_line(self):
        self.adopt_market(plain(False), at="2026-12-01T00:00:00Z")
        for d in range(1, 32):
            self.ingest_market(9500 + d, f"2026-10-{d:02d}T06:00:00Z", plain(False))
        for d in range(1, 31):
            self.ingest_market(9600 + d, f"2026-11-{d:02d}T06:00:00Z", plain(True))
        self.build(REPORT)
        p = self.period_file(REPORT)
        self.assertEqual(p["previous"], "2026-10-31")
        self.assertNotIn("lavoro", p["record"]["market"]["headlines"]["dimensions"])
        self.assertEqual([(d["change"], d.get("dimension")) for d in p["design_changes"]],
                         [("dimension_added", "lavoro")])


class OneMonthProjectTest(FirstPeriodCase, unittest.TestCase):
    """The market project runs daily; the branded project runs on days 1 and 8 only, in October."""

    def test_a_project_with_runs_in_the_month_before_only_is_left_out_of_the_period(self):
        self.adopt(at="2026-09-01T00:00:00Z")
        self.history()
        for run_id, n in ((9401, 1), (9402, 8)):
            self.ingest(run(run_id=run_id, started=series_day(n)), name=f"b-{run_id}.json")
        self.build(REPORT)
        built = self.period_file(REPORT)
        self.assertEqual(set(built["runs"]), {"market"})
        self.assertEqual(set(built["record"]), {"market"})
        self.assertEqual(self.period_file("2026-10-31")["runs"]["brand"], [9401, 9402])


class EpisodesBehindTest(unittest.TestCase):
    """The episodes that may stand beside a change: on the side of its move, and running in
    the later side of the comparison, which starts at the period's first run, 20 October 03:00."""

    FROM = "2026-10-20T03:00:00Z"
    EPISODES = [{"measure": "mean", "side": "above", "first": "2026-10-22", "last_at": "2026-10-31T06:00:00Z"},
                {"measure": "mean", "side": "below", "first": "2026-10-23", "last_at": "2026-10-25T06:00:00Z"},
                {"measure": "mean", "side": "above", "first": "2026-10-10", "last_at": "2026-10-14T06:00:00Z"},
                {"measure": "mean", "side": "above", "first": "2026-10-16", "last_at": "2026-10-20T01:00:00+00:00"},
                {"measure": "mean", "side": "above", "first": "2026-10-17", "last_at": "2026-10-20T06:00:00+00:00"},
                {"measure": "current_share", "side": "above", "first": "2026-10-22", "last_at": "2026-10-31T06:00:00Z"}]

    def test_a_rise_keeps_the_episodes_above_the_range_running_in_the_period(self):
        kept = episodes_behind(self.EPISODES, "mean", 0.5, self.FROM)
        self.assertEqual([e["first"] for e in kept], ["2026-10-22", "2026-10-17"])

    def test_a_fall_keeps_the_episodes_below_the_range(self):
        self.assertEqual([e["first"] for e in episodes_behind(self.EPISODES, "mean", -0.5, self.FROM)],
                         ["2026-10-23"])


class DatesTest(unittest.TestCase):

    def test_italian_writes_the_first_of_the_month_as_1st(self):
        self.assertEqual([fmt_date(d, "it") for d in ("2026-10-01", "2026-10-08", "2026-10-21T06:00:00Z")],
                         ["1° ottobre 2026", "8 ottobre 2026", "21 ottobre 2026"])

    def test_english_dates_are_unchanged(self):
        self.assertEqual([fmt_date(d, "en") for d in ("2026-10-01", "2026-10-08")], ["1 October 2026", "8 October 2026"])


class DocsTest(unittest.TestCase):

    def test_the_readme_dates_a_movement_only_where_the_runs_allow_it(self):
        """Every README sentence that dates a movement says the runs must be daily. Since M30 the deck, the only thing
        the reader gets, dates no movement, and the walk-through says nothing of it."""
        readme = " ".join((REPO / "README.md").read_text(encoding="utf-8").split())
        for sentence in re.findall(r"[^.;]*\bday (?:a|each) movement started[^.;]*", readme):
            self.assertIn("daily", sentence)

    def test_the_architecture_caps_the_domain_lists_across_dimensions_and_projects(self):
        text = " ".join((REPO / "ARCHITECTURE.md").read_text(encoding="utf-8").split())
        self.assertIn("five per list across all dimensions and projects", text)


class SecondReportTest(FirstPeriodCase, unittest.TestCase):

    def test_the_second_report_compares_with_the_first_period_and_the_month_rebuilt_before_it(self):
        self.history()
        self.publish(REPORT)
        for n, start in enumerate(("2026-12-02", "2026-12-09", "2026-12-16", "2026-12-23")):
            self.ingest_market(9201 + n, f"{start}T06:00:00Z", rows_of(24))
        said = self.build("2026-12-31").stdout
        self.assertIn("The period is the month 2026-12, 2026-12-01 to 2026-12-31, the latest month complete by "
                      "2026-12-31.", said)
        self.assertNotRegex(said, r"(?i)\breports?\b")
        self.assertEqual(self.period_file("2026-12-31")["previous"], REPORT)
        whole = self.period_file(REPORT)["projects"]["market"]["dimensions"]["lavoro"]["total"]["mean"]
        self.assertEqual(self.headlines("2026-12-31")["dimensions"]["lavoro"]["mean"]["before"], whole)
        self.assertEqual(self.read("history/reports.json")[0]["previous"], "2026-10-31")
        self.assertEqual(self.period_file("2026-12-31")["record"]["market"]["before"]["period"], REPORT)


if __name__ == "__main__":
    unittest.main()
