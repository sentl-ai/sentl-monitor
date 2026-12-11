"""A first period compared with the month before it, rebuilt from the project's runs (ARCHITECTURE.md §Periods), in
the period file and in its material; the rules every comparison shares with it: a change needs the thresholds of a
single previous period, a verdict change needs a move of the pair's mean, and the domain lists keep five each."""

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

    def comparison(self, date=REPORT):
        return self.period_file(date)["comparison"]

    def question(self, dim, date=REPORT):
        return next(iter(self.comparison(date)["dimensions"]["market"][dim]["questions"].values()))


class FirstPeriodTest(FirstPeriodCase, unittest.TestCase):

    def test_the_period_is_november_compared_with_october_rebuilt_and_neither_is_reported(self):
        self.history()
        proc = self.build(REPORT)
        self.assertEqual(self.period_file(REPORT)["runs"], {"market": [9100 + n for n in NOVEMBER]})
        october = self.period_file("2026-10-31")
        self.assertEqual((october["runs"], october["rebuilt"]), ({"market": [9100 + n for n in OCTOBER]}, True))
        c = self.comparison()
        self.assertEqual((c["previous"], c["range_of"]), ("2026-10-31", ["2026-10-31"]))
        self.assertEqual((c["previous_period"]["from"], c["previous_period"]["to"]), (series_day(1), series_day(12)))
        self.assertEqual(sorted(p.name for p in (self.study / "history/material").glob("*.md")), [f"{REPORT}.md"])
        self.assertFalse((self.study / "history/reports.json").exists())
        self.assertNotIn("first measurement", proc.stdout)
        self.assertNotRegex(proc.stdout, r"(?i)\breports?\b")

    def test_a_dimension_moving_half_a_point_is_a_change_and_one_moving_less_is_not(self):
        self.history()
        self.build(REPORT)
        lavoro, scelta = (self.comparison()["dimensions"]["market"][d]["mean"] for d in ("lavoro", "scelta"))
        self.assertEqual((lavoro["previous"], lavoro["now"], lavoro["periods"]), (3.0, 3.5, 1))
        self.assertAlmostEqual(lavoro["delta"], 0.5)
        self.assertTrue(lavoro["changed"])
        self.assertEqual(scelta["previous"], 3.0)
        self.assertAlmostEqual(scelta["now"], 82 / 24)
        self.assertFalse(scelta["changed"])

    def test_a_question_gaining_the_subject_by_20_points_is_a_change_and_one_by_10_is_not(self):
        self.history()
        self.build(REPORT)
        choice, work = self.question("scelta")["presence"], self.question("lavoro")["presence"]
        self.assertEqual(choice["previous"], 0.0)
        self.assertAlmostEqual(choice["now"], 5 / 24)
        self.assertTrue(choice["changed"])
        self.assertEqual(work["previous"], 0.5)
        self.assertAlmostEqual(work["now"], 15 / 24)
        self.assertFalse(work["changed"])

    def test_a_fact_whose_current_share_moves_is_a_change(self):
        self.history()
        self.build(REPORT)
        share = self.question("prezzo")["current_share"]
        self.assertEqual((share["previous"], share["periods"]), (0.0, 1))
        self.assertAlmostEqual(share["now"], 10 / 24)
        self.assertTrue(share["changed"])
        self.assertNotIn("current_share", self.question("scelta"))

    def test_the_project_mean_of_each_month_is_compared(self):
        self.history()
        self.build(REPORT)
        project = self.comparison()["projects"]["market"]
        self.assertEqual(project["dimensions"], ["lavoro", "prezzo", "scelta"])
        self.assertAlmostEqual(project["mean"]["previous"], (72 / 24 + 3.0 + 3.0) / 3)
        self.assertAlmostEqual(project["mean"]["now"], (97 / 24 + 82 / 24 + 3.5) / 3)
        self.assertTrue(project["mean"]["changed"])

    def test_a_verdict_change_needs_the_pair_s_mean_to_move_by_the_threshold(self):
        self.history()
        self.build(REPORT)
        c = self.comparison()
        self.assertEqual(sorted((v["dimension"], v["model"], v["from"], v["to"]) for v in c["verdict_changes"]),
                         [("lavoro", GEM, "mixed", "favourable"), ("prezzo", GEM, "mixed", "favourable"),
                          ("scelta", GEM, "mixed", "favourable")])
        price = self.period_file(REPORT)["projects"]["market"]["dimensions"]["prezzo"]["questions"]
        self.assertEqual(len(price), 1)

    def test_the_new_domains_are_the_five_cited_by_most_answers_ties_broken_by_name(self):
        self.history()
        self.build(REPORT)
        c = self.comparison()
        self.assertEqual([(d["dimension"], d["domain"], d["answers"]) for d in c["domains"]["new"]],
                         [("prezzo", "avenello.example", 10), ("prezzo", "listino.example", 10),
                          ("lavoro", "contratti.example", 9), ("lavoro", "paghe.example", 9),
                          ("scelta", "classifica.example", 5)])
        [moved] = c["presence_sources"]
        self.assertEqual(moved["dimension"], "scelta")
        self.assertEqual(moved["new"], [{"domain": "classifica.example", "answers": 5}]
                         + [{"domain": f"voto{n}.example", "answers": 1} for n in range(20, 24)])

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
        c = self.comparison()
        self.assertEqual((c["previous"], c["range_of"]), (None, []))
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
        c = self.comparison()
        self.assertEqual(c["dimensions"]["market"]["prezzo"]["status"], "new_baseline")
        self.assertEqual([(d["change"], d.get("since")) for d in c["design_changes"]], [("criteria", "2026-11-24")])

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
        [change] = self.comparison()["design_changes"]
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
        self.assertEqual([(d["change"], d.get("dimension")) for d in self.comparison()["design_changes"]],
                         [("dimension_archived", "lavoro")])

    def test_an_assistant_silent_in_the_last_run_before_any_version_is_not_said_to_stop(self):
        self.adopt_market(rows_of(1), at="2026-12-02T00:00:00Z")
        for n in range(1, 25):
            self.ingest_market(9100 + n, series_day(n), [r for r in rows_of(n) if n < 24 or r[1] != GEM])
        self.build(REPORT)
        self.assertEqual(self.comparison()["previous"], "2026-10-31")
        self.assertEqual(self.comparison()["design_changes"], [])

    def test_an_assistant_added_between_the_months_is_stated(self):
        self.history(days=OCTOBER)
        edited = market_project()
        edited["project"]["researcher_model_ids"].append(NEW)
        self.edit(edited, 12)
        for n in NOVEMBER:
            self.ingest_market(9100 + n, series_day(n), rows_of(n) + [(PRICE_Q, NEW, *OLD_PRICE),
                                                                      (CHOICE_Q, NEW, *NOT_CHOSEN), (WORK_Q, NEW, *EMPLOYER)])
        self.build(REPORT)
        changes = [d for d in self.comparison()["design_changes"] if d["change"] == "models"]
        self.assertEqual([(d["added"], d["removed"], d["basis"]) for d in changes], [([NEW], [], [GPT, GEM])])


class FirstPeriodMaterialTest(FirstPeriodCase, unittest.TestCase):
    """The material of a first period compared with the month before: what the deck is written from."""

    def setUp(self):
        super().setUp()
        self.history()
        self.build(REPORT)
        self.material = (self.study / f"history/material/{REPORT}.md").read_text(encoding="utf-8")

    def changes(self):
        return self.material.split("## Changes since the previous period", 1)[1]

    def material_block(self, dimension):
        return self.changes().split(f"### Dimension {dimension}:", 1)[1].split("\n### ", 1)[0]

    def test_the_material_states_an_episode_s_first_date_beside_the_change_it_explains(self):
        self.assertIn("episode", self.material_block("Prezzo"))
        self.assertIn("2026-11-21", self.material_block("Prezzo"))
        self.assertIn("2026-11-19", self.material_block("Lavoro"))
        self.assertNotIn("episode", self.material_block("Scelta"))

    def test_the_material_names_the_rebuilt_month_it_compares_with(self):
        header = self.changes().split("\n### ", 1)[0]
        self.assertIn("Compared with the period of 2026-10-31", header)
        self.assertIn("rebuilt from the project's earlier runs", header)

    def test_an_episode_note_is_printed_once_under_its_question(self):
        block = self.material_block("Lavoro")
        self.assertEqual(block.count("episode behind"), 1)
        self.assertLess(block.index("- «"), block.index("episode behind"))

    def test_the_material_s_metric_lines_give_the_previous_period_and_the_range(self):
        lines = self.changes().split("### Verdict", 1)[0]
        self.assertIn("mean: now 3,5, previous 3,0, delta +0,5, range 3,0 to 3,0 over 1 earlier period(s): CHANGE CALLED",
                      lines)

    def test_the_material_says_previous_period_and_this_period(self):
        changes = self.changes()
        self.assertIn("Previous period, score", changes)
        self.assertIn("This period, score", changes)
        self.assertIn("mixed (mean 2,5) in the previous period, favourable (mean 4,7) in this one", changes)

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
        c = self.comparison()
        self.assertEqual((c["previous"], c["dimensions"]["market"]["lavoro"]["status"]), ("2026-10-31", "new"))
        self.assertEqual([(d["change"], d.get("dimension")) for d in c["design_changes"]],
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
        self.assertEqual(set(self.comparison()["dimensions"]), {"market"})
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


class VerdictMoveTest(StudyCase, unittest.TestCase):

    def test_with_two_earlier_periods_a_verdict_change_needs_a_move_of_0_3(self):
        """Weekly reports on ISO weeks, daily runs from Monday 5 October: the first report on Sunday 25 October compares
        with two rebuilt weeks. Acme Chat's employer mean goes from 22/7 to 25/7 (0.43), Orbit Reason's from 24/7 to
        25/7 (0.14); both cross into favourable."""
        def rows(d):
            week, i = divmod(d - 1, 7)
            gpt = 4 if (week < 2 and i == 0) or (week == 2 and i < 4) else 3
            gem = 4 if (week < 2 and i < 3) or (week == 2 and i < 4) else 3
            return [(PRICE_Q, m, *OLD_PRICE) for m in (GPT, GEM)] + [(CHOICE_Q, m, *NOT_CHOSEN) for m in (GPT, GEM)] + [
                (WORK_Q, GPT, EMPLOYER[0], gpt, EMPLOYER[2]), (WORK_Q, GEM, EMPLOYER[0], gem, EMPLOYER[2])]
        self.adopt_market(rows(1), report_every="weekly")
        study = self.read("study.json")
        study["bucket"] = "week"
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False), encoding="utf-8")
        for d in range(1, 22):
            self.ingest_market(9300 + d, f"2026-10-{d + 4:02d}T06:00:00Z", rows(d))
        self.build("2026-10-25")
        c = self.period_file("2026-10-25")["comparison"]
        self.assertEqual(c["range_of"], ["2026-10-11", "2026-10-18"])
        self.assertEqual([(v["dimension"], v["model"], v["from"], v["to"]) for v in c["verdict_changes"]],
                         [("lavoro", GPT, "mixed", "favourable")])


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
        c = self.comparison("2026-12-31")
        self.assertEqual((c["previous"], c["range_of"]), (REPORT, ["2026-10-31", REPORT]))
        self.assertEqual(c["previous_period"]["from"], series_day(13))
        whole = self.period_file(REPORT)["projects"]["market"]["dimensions"]["lavoro"]["total"]["mean"]
        self.assertEqual(c["dimensions"]["market"]["lavoro"]["mean"]["previous"], whole)
        self.assertEqual(c["dimensions"]["market"]["lavoro"]["mean"]["periods"], 2)
        self.assertEqual(self.read("history/reports.json")[0]["previous"], "2026-10-31")
        self.assertEqual(self.period_file("2026-12-31")["record"]["market"]["before"]["period"], REPORT)


if __name__ == "__main__":
    unittest.main()
