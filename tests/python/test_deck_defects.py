"""M43 defects closed by M52: a retired assistant's name, the assistants each project asks, the counts check reads, and the
pages and sites the sources and actions slides print."""

import unittest
from collections import Counter
from unittest import mock

from test_deck import DeckCase
from sentlmon import check, deck, period
from sentlmon.i18n import DECK


class RetiredNameTest(unittest.TestCase):
    """A model Sentl no longer lists keeps the public name an earlier period recorded."""

    def test_an_earlier_period_s_name_is_kept(self):
        earlier = [{"names": {"acme/chat-mini": "Acme Chat Mini"}}]
        self.assertEqual(period._names({"acme/chat-mini"}, {}, earlier), {"acme/chat-mini": "Acme Chat Mini"})

    def test_a_listed_name_wins_and_a_name_made_from_the_id_is_not_taken(self):
        self.assertEqual(period._names({"acme/chat-mini"}, {"acme/chat-mini": {"name": "Acme Chat Mini 2"}},
                                       [{"names": {"acme/chat-mini": "Acme Chat Mini"}}]),
                         {"acme/chat-mini": "Acme Chat Mini 2"})
        self.assertEqual(period._names({"orbit/reason-lite"}, {}, [{"names": {"orbit/reason-lite": "reason-lite (orbit)"}},
                                                                    {"names": {"orbit/reason-lite": "Orbit Reason Lite"}}]),
                         {"orbit/reason-lite": "Orbit Reason Lite"})
        self.assertEqual(period._names({"orbit/reason-lite"}, {}, []), {"orbit/reason-lite": "reason-lite (orbit)"})


class AssistantsEachTest(unittest.TestCase):
    """Two projects asking 2 and 4 assistants: the opening gives no count the list of five beside it contradicts."""

    def model(self, runs=2):
        row = {"runs": runs, "rounds": [1, 1 if runs == 1 else 2]}
        return {"method": [{**row, "assistants": ["Acme Chat", "Orbit Reason"]},
                           {**row, "assistants": ["Acme Chat", "Orbit Reason", "Nimbus", "Vela"]}],
                "totals": {"assistants": 5}, "spread": [(6, 1)], "maker_list": ["Acme", "Orbit", "Nimbus", "Vela", "Polar"]}

    def test_the_opening_says_each_project_has_its_own_assistants(self):
        for runs in (1, 2):
            with self.subTest(runs=runs):
                line = deck._reading_line(self.model(runs), DECK["it"], "it")
                self.assertNotIn("2 o 4", line)
                self.assertIn("appendice", line)

    def test_one_count_for_every_project_is_given(self):
        m = self.model()
        m["method"][1]["assistants"] = m["method"][1]["assistants"][:2]
        self.assertIn("a 2 di questi assistenti", deck._reading_line(m, DECK["it"], "it"))


class CountTest(unittest.TestCase):

    def test_check_holds_a_count_with_a_possessive_to_the_figures(self):
        for text, lang in (("1 of its 21 answers", "en"), ("1 delle sue 21 risposte", "it")):
            with self.subTest(text):
                self.assertTrue(check._figures(text, lang, (set(), set(), set())))
                self.assertEqual(check._figures(text, lang, (set(), set(), {(1, 21)})), [])


class FactTotalsTest(unittest.TestCase):
    """The facts slide may cite a count over all its rows ("122 of 273"), as DECK.md asks."""

    def row(self, label, current, both, outdated, silent):
        given = current + outdated + silent
        return {"project": "P", "dimension": "D", "dimensions": ["D"], "label": label, "given": given, "current": current,
                "both": both, "outdated": outdated, "silent": silent, "judged": given, "asked": 1,
                "bands": {"1-2": 0, "3": 0, "4-5": 0}, "sites": {"old": Counter(), "new": Counter()}}

    def pairs(self):
        a, b = self.row("A", 10, 2, 4, 1), self.row("B", 15, 3, 5, 2)
        # The questions hold the rows' answers again: only the rows are added up.
        block = {"rows": [a, b], "questions": [a, b], "figures": [], "placed": [], "responses": [],
                 "sources": {"owned": 0, "foil": 0, "third": 0, "third_only": 0, "answers": 0, "domains": [], "third_domains": [],
                             "foil_domains": []}}
        m = {"changed": [], "blocks": {"reach": {"rows": []}, "description": {"rows": []}, "facts": block}}
        period_ = {"projects": {}, "record": {}}
        return deck._allowed_figures(m, period_)[2]

    def test_the_sum_of_both_of_the_sum_of_current_is_allowed(self):
        self.assertIn((5, 25), self.pairs())

    def test_the_sums_of_outdated_and_of_silent_of_given_are_allowed(self):
        self.assertIn((9, 37), self.pairs())
        self.assertIn((3, 37), self.pairs())

    def test_a_count_no_row_and_no_total_holds_is_not_allowed(self):
        self.assertNotIn((6, 25), self.pairs())

    def test_a_count_of_one_row_is_still_allowed(self):
        self.assertIn((2, 10), self.pairs())
        self.assertIn((3, 15), self.pairs())


class SourcesTest(DeckCase, unittest.TestCase):

    def test_a_site_s_whole_count_is_not_printed_among_pages(self):
        row = {"outdated": 5, "current": 10,
               "sites": {"old": Counter({"prezzi.example": 5, "prezzi.example/avena": 5}), "new": Counter()}}
        self.assertEqual(deck._telling(row, lambda domain: "third")["third"], [("prezzi.example/avena", 5)])

    def test_an_answer_citing_a_page_twice_counts_once(self):
        answer = {"answer": "Costa 1,90 €.", "day": "2026-10-05",
                  "sources": [{"url": "https://prezzi.example/avena"}, {"url": "https://prezzi.example/avena?ref=2"}]}
        with mock.patch.object(deck, "fact_terms", return_value={"1,90 €"}), \
                mock.patch.object(deck, "classify", return_value="outdated_only"):
            self.assertEqual(deck._sites_by_term({}, [answer])["old"], Counter({"prezzi.example/avena": 1}))

    def test_the_text_may_cite_any_site_or_page_count_the_sources_slide_prints(self):
        folder, study, period_, _ = self.model_args({})
        m = deck.build_model(folder, study, period_, {})
        s = m["blocks"]["description"]["sources"]
        s.update(answers=97, third_all={**s["third_all"], "altro.example": 41}, owned_pages=[("avenello.example/prezzi", 43)],
                 third_pages=[("altro.example/lista", 47)])
        pairs = deck._allowed_figures(m, period_)[2]
        for pair in ((41, 97), (43, 97), (47, 97)):
            self.assertIn(pair, pairs)


class ActionTest(unittest.TestCase):

    def test_us_inside_an_address_is_no_first_person(self):
        self.assertIsNone(deck.FIRST_PERSON.search("Aggiornare avenello.example/about-us con il prezzo"))
        self.assertIsNotNone(deck.FIRST_PERSON.search("Ask the guide to list us"))

    def test_checking_a_listing_is_no_request_for_one(self):
        m = {"blocks": {"description": {"sources": {"third_all": {"prezzi.example": 3}}}}}
        for what in ("Check the listing on prezzi.example", "Verificare la scheda di Avenello su prezzi.example"):
            with self.subTest(what):
                self.assertEqual(deck._listed_already({"actions": [{"what": what}]}, m), [])
        self.assertTrue(deck._listed_already({"actions": [{"what": "Chiedere una scheda su prezzi.example"}]}, m))

    def test_a_reason_counting_a_page_of_the_site_draws_no_count_of_the_whole_site(self):
        with mock.patch.object(deck, "_site_counts", return_value=[("prezzi.example", 50, 80, None, None)]):
            counted = deck._why_site({"why": "prezzi.example/avena è citata da 32 risposte su 80."}, 1, {}, {}, DECK["it"],
                                     slide=4)
            bare = deck._why_site({"why": "Le risposte citano prezzi.example."}, 1, {}, {}, DECK["it"], slide=4)
        self.assertEqual(counted, "")
        self.assertIn("50", bare)


if __name__ == "__main__":
    unittest.main()
