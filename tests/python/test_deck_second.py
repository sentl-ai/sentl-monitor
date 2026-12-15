"""The second edition of the deck: what changed since the bucket before, drawn from the period's record, and what became
of the actions of the deck before it."""

import json
import re
import unittest

from fixtures import NEW
from sentlmon import deck
from test_deck import DATE, DeckCase, fake_pdf
from test_insights_period import CURRENT, rows

LATER = "2026-11-30"
LATER_RUN = "2026-11-09T06:00:00Z"
THEN = "Risposte che nominano Avenello: 0 su 2"
WHAT = "Pubblicare una pagina di confronto su avenello.example"


class SecondCase(DeckCase, unittest.TestCase):

    answers = None
    old = False  # the earlier period as one built before names were read in the answers' text

    def setUp(self):
        super().setUp()
        if self.old:
            path = self.study / "history" / "periods" / f"{DATE}.json"
            period = json.loads(path.read_text(encoding="utf-8"))
            del period["names_counted_in"]
            path.write_text(json.dumps(period, ensure_ascii=False), encoding="utf-8")
        self.first = self.filled()
        self.save_doc(self.first)
        self.cli("check", "--study", self.study, self.path, check=0)
        self.ingest_market(9102, LATER_RUN, self.answers or rows())
        self.built = self.build(LATER)
        self.made = self.cli("deck", "--study", self.study, "--date", LATER, check=0)
        self.later = self.study / "reports" / f"{LATER}.deck.json"

    def model(self, doc=None):
        folder, _, study, period, _ = deck.load(self.study, LATER)
        return deck.build_model(folder, study, period, doc or {})

    def second(self, **earlier):
        doc = {**json.loads(json.dumps(self.first)), "date": LATER,
               "changed": {"market": {"title": "A novembre il confronto con ottobre è provvisorio",
                                      "read": "Una frase su cosa mostra il confronto."}},
               "earlier": {"date": DATE, "actions_title": "Cosa è successo alle azioni proposte",
                           "now": ["Risposte che nominano Avenello: 0 su 2"]}}
        doc["earlier"].update(earlier)
        return doc

    def problems(self, doc):
        self.later.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return "\n".join(deck.check(self.study, self.later, LATER))


class SkeletonTest(SecondCase):

    def test_the_text_to_fill_carries_the_earlier_deck_and_the_slide_of_what_changed(self):
        written = json.loads(self.later.read_text(encoding="utf-8"))
        self.assertEqual(written["earlier"], {"date": DATE, "actions_title": deck.TODO, "now": [deck.TODO]})
        self.assertEqual(written["changed"], {"market": {"title": deck.TODO, "observed": deck.TODO, "trend": deck.TODO,
                                                         "explanation": ""}})

    def test_a_first_edition_has_neither(self):
        # October's bucket before, September, holds no run.
        written = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("earlier", written)
        self.assertNotIn("changed", written)

    def test_the_figures_file_lists_the_earlier_actions_and_both_buckets(self):
        text = (self.study / "history" / "deck" / f"{LATER}.figures.md").read_text(encoding="utf-8")
        self.assertIn(f"The actions of the deck of {DATE}", text)
        self.assertIn("### market (Mercato): November 2026 against October 2026", text)
        self.assertIn("Acme Chat: October 2026 naming the subject 2 su 3", text)
        self.assertIn(WHAT, text)
        self.assertIn(THEN, text)

    def test_a_deck_written_before_the_earlier_one_was_final_gains_the_field_and_keeps_its_text(self):
        doc = self.second()
        del doc["earlier"]
        self.later.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        self.cli("deck", "--study", self.study, "--date", LATER, check=0)
        kept = json.loads(self.later.read_text(encoding="utf-8"))
        self.assertEqual(kept["found"], doc["found"])
        # The read written before M52 is the finding's observed.
        self.assertEqual(kept["changed"], {"market": {"title": doc["changed"]["market"]["title"],
                                                      "observed": doc["changed"]["market"]["read"], "trend": "",
                                                      "explanation": ""}})
        self.assertEqual(kept["earlier"]["now"], [deck.TODO])

    def test_the_title_and_read_an_earlier_version_asked_under_earlier_move_to_the_slide_of_what_changed(self):
        doc = self.second(title="Un titolo di prima", read="Una frase di prima.")
        del doc["changed"]
        self.later.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        self.cli("deck", "--study", self.study, "--date", LATER, check=0)
        kept = json.loads(self.later.read_text(encoding="utf-8"))
        self.assertEqual(kept["changed"], {"market": {"title": "Un titolo di prima", "observed": "Una frase di prima.",
                                                      "trend": deck.TODO, "explanation": ""}})
        self.assertNotIn("title", kept["earlier"])


class ProgressTest(DeckCase, unittest.TestCase):
    """A session the host compacts starts again: `deck` tells it where the text stands."""

    def said(self):
        return self.cli("deck", "--study", self.study, "--date", DATE, check=0).stdout

    def test_deck_counts_the_texts_left_to_write(self):
        self.assertRegex(self.said(), r"\d+ texts left")
        self.save_doc(self.filled())
        self.assertIn("0 texts left", self.said())

    def test_check_names_the_fields_left_to_write(self):
        doc = self.filled()
        doc["found"]["title"], doc["actions"][0]["why"] = deck.TODO, deck.TODO
        found = self.problems(doc)
        self.assertIn("found.title", found)
        self.assertIn("actions[1].why", found)

    def test_deck_names_the_notes_of_an_earlier_session(self):
        self.assertNotIn("notes", self.said())
        (self.study / "history" / "deck" / f"{DATE}.notes.md").write_text("Risultati letti.", encoding="utf-8")
        self.assertIn(f"{DATE}.notes.md", self.said())


class FiguresTest(SecondCase):

    def test_the_comparison_is_the_record_s(self):
        c = self.model()["changed"][0]
        self.assertEqual((c["key"], c["before"]["start"], c["bucket"]["start"]),
                         ("market", "2026-10-01T00:00:00Z", "2026-11-01T00:00:00Z"))
        self.assertEqual(c["figures"]["current"], {"before": 0.5, "now": 0.5, "delta": 0.0, "cells": 2})
        self.assertEqual((c["models"], c["questions"], c["none"]), ((2, 2), (3, 3), None))
        self.assertEqual([e["start"][:7] for e in c["series"]], ["2026-08", "2026-09", "2026-10", "2026-11"][2:])

    def test_the_actions_come_from_the_earlier_deck(self):
        self.assertEqual(self.model()["earlier"], {"date": DATE, "actions": [{"what": WHAT, "then": THEN}]})


class NoEarlierActionsTest(SecondCase):
    """An earlier deck that proposed no action: the deck draws no slide of earlier actions and asks for no `earlier`."""

    def setUp(self):
        super().setUp()
        doc = json.loads((self.study / "reports" / f"{DATE}.deck.json").read_text(encoding="utf-8"))
        doc["actions"] = []
        (self.study / "reports" / f"{DATE}.deck.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def test_no_slide_of_earlier_actions_is_drawn(self):
        self.assertIsNone(self.model()["earlier"])


class ChangedFactTest(SecondCase):

    answers = rows(price=(CURRENT, CURRENT))

    def test_a_figure_that_moved_carries_its_difference_and_no_label(self):
        c = self.model()["changed"][0]
        self.assertEqual(c["figures"]["current"], {"before": 0.5, "now": 1.0, "delta": 0.5, "cells": 2})
        self.assertNotIn("change", c["figures"]["current"])


class NothingComparableTest(SecondCase):
    """November's record as if an assistant October did not have had answered: no cell is common to the two months."""

    def setUp(self):
        super().setUp()
        path = self.study / "history" / "periods" / f"{LATER}.json"
        period = json.loads(path.read_text(encoding="utf-8"))
        rec = period["record"]["market"]
        rec["common"], rec["figures"] = [], None
        for cell in rec["bucket"]["cells"]:
            cell["model"] = NEW
        path.write_text(json.dumps(period, ensure_ascii=False), encoding="utf-8")

    def test_the_opening_says_the_assistants_differ_and_no_slide_of_what_changed_is_drawn(self):
        c = self.model()["changed"][0]
        self.assertEqual((c["none"], c["figures"]), ("models", {}))
        doc = self.second()
        del doc["changed"]
        self.later.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        page = deck.page_of(self.study, LATER)[0]
        self.assertNotIn('class="slide changed', page)
        opening = re.search(r'<section class="slide opening.*?</section>', page, re.S).group(0)
        self.assertIn("modelli diversi", opening)


class CheckTest(SecondCase):

    def test_a_complete_second_edition_passes(self):
        self.assertEqual(self.problems(self.second()), "")

    def test_a_deck_with_no_earlier_part_is_refused(self):
        doc = self.second()
        del doc["earlier"]
        self.assertIn(f"the deck of {DATE} comes before", self.problems(doc))

    def test_a_first_edition_cannot_claim_one(self):
        doc = self.filled(earlier={"date": "2026-01-31", "now": []})
        self.save_doc(doc)
        self.assertIn("no deck with actions comes before", "\n".join(deck.check(self.study, self.path, DATE)))

    def test_every_earlier_action_needs_its_figure_today(self):
        self.assertIn("1 earlier action", self.problems(self.second(now=[])))

    def test_a_figure_today_needs_a_figure(self):
        self.assertIn("carries no figure", self.problems(self.second(now=["Il dato è migliorato"])))

    def test_a_figure_the_period_does_not_hold_is_refused(self):
        self.assertIn("7", self.problems(self.second(now=["Risposte che nominano Avenello: 7 su 9"])))

    def test_a_cause_is_refused(self):
        for text in ("Il dato sale grazie alla pagina pubblicata", "The figure rose thanks to the new page"):
            with self.subTest(text):
                doc = self.second()
                doc["changed"]["market"]["read"] = text
                self.assertIn("cause", self.problems(doc))

    def test_the_slide_of_what_changed_needs_its_texts(self):
        doc = self.second()
        doc["changed"] = {}
        self.assertIn("changed market title and observed are missing", self.problems(doc))

    def test_a_slide_of_what_changed_for_a_project_not_compared_is_refused(self):
        doc = self.second()
        doc["changed"]["other"] = {"title": "Un titolo", "read": "Una frase."}
        self.assertIn("changed other is filled", self.problems(doc))

    def test_the_title_and_read_under_earlier_are_refused_with_where_they_go(self):
        self.assertIn("now `changed.<project key>`", self.problems(self.second(title="Un titolo", read="Una frase.")))


class PackTest(SecondCase):

    def test_a_slim_pack_carries_what_the_second_edition_reads(self):
        pack, target = self.study.parent / "study.zip", self.study.parent / "carried"
        self.cli("pack", "--study", self.study, "--out", pack, check=0)
        self.cli("unpack", "--study", target, pack, check=0)
        self.study = target
        (target / "inbox").mkdir()
        self.build(LATER)
        (target / "history" / "runs" / "market" / "9101.json.gz").unlink()  # a later report leaves this deck's runs out
        self.assertEqual(self.model()["earlier"]["date"], DATE)
        self.assertEqual(self.model()["changed"][0]["before"]["period"], DATE)


class SlidesTest(SecondCase):

    def page(self):
        self.later.write_text(json.dumps(self.second(), ensure_ascii=False), encoding="utf-8")
        return deck.page_of(self.study, LATER)[0]

    def test_what_changed_follows_the_summary_and_the_earlier_actions_precede_the_new(self):
        kinds = re.findall(r'<section class="slide (\w+)', self.page())
        self.assertEqual(kinds[:4], ["cover", "opening", "found", "changed"])
        self.assertEqual(kinds[kinds.index("earlier"):kinds.index("earlier") + 3], ["earlier", "actions", "method"])
        self.assertLess(kinds.index("sources"), kinds.index("earlier"))

    def test_the_actions_slide_shows_the_action_and_both_figures(self):
        slide = re.search(r'<section class="slide earlier.*?</section>', self.page(), re.S).group(0)
        for text in (WHAT, THEN, "31 ottobre 2026"):
            self.assertIn(text, slide)

    def test_the_changed_slide_shows_both_buckets_the_chart_and_what_is_compared(self):
        slide = re.search(r'<section class="slide changed.*?</section>', self.page(), re.S).group(0)
        self.assertIn("Novembre 2026 a confronto con ottobre 2026", slide)
        self.assertIn("<svg", slide)
        self.assertIn("La tabella confronta solo le risposte poste e valutate allo stesso modo nei due mesi: 3 domande su 3, da 2 assistenti su 2.", slide)

    def test_a_first_edition_shows_neither(self):
        self.save_doc(self.first)
        kinds = re.findall(r'<section class="slide (\w+)', deck.page_of(self.study, DATE)[0])
        self.assertNotIn("changed", kinds)
        self.assertNotIn("earlier", kinds)

    def test_the_second_edition_renders_with_its_two_slides(self):
        self.later.write_text(json.dumps(self.second(), ensure_ascii=False), encoding="utf-8")
        count = deck.page_of(self.study, LATER)[1]
        deck.render(self.study, LATER, printer=fake_pdf(count))
        self.assertTrue((self.study / "reports" / f"{LATER}.deck.pdf").exists())


if __name__ == "__main__":
    unittest.main()
