"""M53: four labels the code drew on a snapshot deck that a reader could not read: a column of old figures no fact can
hold, "0" for an empty list, a column of answers citing other sites that every answer fills, and a count of runs read
as the times a question was asked."""

import json
import unittest
from collections import Counter
from unittest import mock

from test_deck import DATE, DeckCase, fake_pdf
from sentlmon import deck, period
from sentlmon.i18n import DECK


class FactsWithoutOldFigureTest(DeckCase, unittest.TestCase):
    """A study whose facts hold no outdated term: no column, legend or caption speaks of an old figure or of today's."""

    def html(self):
        self.save_doc(self.filled())
        with mock.patch.object(deck.fit, "heights", lambda page, css: [900.0] * page.count("<section")):
            deck.render(self.study, DATE, skip_check=True, printer=fake_pdf(10))
        return (self.study / "reports" / f"{DATE}.deck.html").read_text(encoding="utf-8")

    def drop_outdated_terms(self):
        path = self.study / "study.json"
        study = json.loads(path.read_text(encoding="utf-8"))
        for q in (q for p in study["projects"] for d in p["dimensions"] for q in d["questions"]):
            for f in q.get("facts") or []:
                f["outdated"] = []
        path.write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        self.build(DATE)

    def test_no_outdated_term_draws_no_old_figure_and_calls_no_fact_today_s(self):
        self.drop_outdated_terms()
        html = self.html()
        for label in ("Solo un dato vecchio", "solo un dato vecchio", "dato di oggi", "Dato di oggi"):
            self.assertNotIn(label, html)
        self.assertIn("risposte che riportano il dato", html)
        self.assertIn('class="rows facts-rows plain', html)

    def test_an_outdated_term_keeps_the_old_figure_s_column(self):
        html = self.html()
        self.assertIn("Solo un dato vecchio", html)
        self.assertIn("Dato di oggi", html)
        self.assertNotIn("facts-rows plain", html)

    def test_the_method_row_counts_the_times_each_question_was_asked(self):
        row = deck.build_model(*self.model_args({}))["method"][0]
        self.assertEqual(row["asked"], row["runs"] * row["rounds"][1])


class SourcesTest(unittest.TestCase):
    """The third column counts the answers citing only other sites: almost every answer cites some, so a count of
    those says nothing."""

    @staticmethod
    def sources(**changes):
        s = {"with_sources": 10, "answers": 10, "owned": 2, "foil": 3, "third": 10, "third_only": 6,
             "third_domains": [{"domain": "rivista.example", "answers": 5}], "third_all": {"rivista.example": 5},
             "third_naming": {}, "reviews": {}, "owned_pages": [], "domains": [], "foil_domains": []}
        return {**s, **changes}

    @classmethod
    def table(cls, **changes):
        m = {"blocks": {b: {"rows": [], "sources": cls.sources(**changes)} for b in deck.BLOCKS}, "foil_sites": True}
        m["blocks"]["reach"]["rows"] = [{"project": "P"}]
        return deck._sources_table({}, m, DECK["it"], "Avenello")

    def test_the_table_draws_the_answers_citing_only_other_sites(self):
        html = self.table()
        self.assertIn("Citano solo altri siti", html)
        self.assertIn("6 su 10", html)
        self.assertNotIn("10 su 10", html)

    def test_authors_count_the_answers_citing_only_other_sites(self):
        reader = mock.Mock(author=lambda d: {"avenello.example": "owned", "avoria.example": "Avoria"}.get(d, "third"))
        cite = lambda *domains: {"sources": [{"domain": d, "url": f"https://{d}/a"} for d in domains]}
        counts = period._authors([cite("rivista.example"), cite("rivista.example", "avenello.example"),
                                  cite("avoria.example", "blog.example"), cite("blog.example"), {"sources": []}], reader)
        self.assertEqual((counts["third"], counts["third_only"], counts["with_sources"]), (4, 2, 4))

    def test_check_accepts_the_count_of_answers_citing_only_other_sites(self):
        row = {"project": "P", "dimension": "D", "dimensions": ["D"], "label": "A", "given": 4, "current": 3, "both": 0,
               "outdated": 0, "silent": 1, "judged": 4, "asked": 1, "bands": {"1-2": 0, "3": 0, "4-5": 0},
               "sites": {"old": Counter(), "new": Counter()}}
        block = {"rows": [row], "questions": [row], "figures": [], "placed": [], "responses": [], "sources": self.sources()}
        m = {"changed": [], "blocks": {"reach": {"rows": []}, "description": {"rows": []}, "facts": block}}
        self.assertIn((6, 10), deck._allowed_figures(m, {"projects": {}, "record": {}})[2])


class TimesAskedTest(unittest.TestCase):
    """The method column says how many times each question was put to each assistant."""

    def test_a_snapshot_of_one_run_of_three_rounds(self):
        row = {"runs": 1, "rounds": [3, 3], "asked": 3, "schedule": "none"}
        self.assertEqual(deck._ran(row, DECK["en"]), "3 times to each assistant")
        self.assertEqual(deck._ran(row, DECK["it"]), "3 volte a ogni assistente")

    def test_a_monitored_study_of_four_weekly_runs_of_one_round(self):
        row = {"runs": 4, "rounds": [1, 1], "asked": 4, "schedule": "weekly"}
        self.assertEqual(deck._ran(row, DECK["en"]), "4 times to each assistant, scheduled every week")
        self.assertEqual(deck._ran(row, DECK["it"]), "4 volte a ogni assistente, in programma ogni settimana")

    def test_runs_of_different_rounds_give_their_total(self):
        row = {"runs": 2, "rounds": [1, 3], "asked": 4, "schedule": None}
        self.assertEqual(deck._ran(row, DECK["en"]), "4 times to each assistant, in 2 readings")

    def test_one_time_reads_once(self):
        self.assertEqual(deck._ran({"runs": 1, "rounds": [1, 1], "asked": 1, "schedule": "none"}, DECK["en"]),
                         "once to each assistant")
        self.assertEqual(deck._ran({"runs": 1, "rounds": [1, 1], "asked": 1, "schedule": "none"}, DECK["it"]),
                         "1 volta a ogni assistente")


if __name__ == "__main__":
    unittest.main()
