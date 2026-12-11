"""M52: the slides come from a catalogue the period's `record` chooses, a finding is written in three fields (observed,
trend, explanation), and a bucket of a few runs ranks no question, assistant or competitor."""

import json
import re
import unittest
from unittest import mock

from test_deck import DATE, DeckCase
from test_deck_trend import NoEarlierDeckCase, headline
from test_quick import QuickCase
from sentlmon import deck, labels, quick


def kinds(page):
    return re.findall(r'<section class="slide (\w+)', page)


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def slide_of(page, kind):
    return re.search(rf'<section class="slide {kind}.*?</section>', page, re.S).group(0)


class CatalogueTest(NoEarlierDeckCase, unittest.TestCase):
    """October is compared with September: the slides follow the catalogue, whatever order the writer gives."""

    def test_the_slides_follow_the_catalogue(self):
        doc = self.complete()
        doc["blocks"] = dict(reversed(list(doc["blocks"].items())))
        self.save_doc(doc)
        m = deck.build_model(*self.model_args(doc))
        expected = (["cover", "opening", "found", "changed", *deck.present(m)] + ["sources"] * bool(deck._any_sources(m))
                    + ["actions", "method", "questions"])
        self.assertEqual(list(dict.fromkeys(kinds(deck.page_of(self.study, DATE)[0]))), expected)


class NoCommonCellTest(NoEarlierDeckCase, unittest.TestCase):
    """September and October share no cell: the record compares nothing, so the deck draws no slide of what changed and
    the opening says why."""

    def setUp(self):
        super().setUp()
        path = self.study / "history" / "periods" / f"{DATE}.json"
        period = json.loads(path.read_text(encoding="utf-8"))
        rec = period["record"]["market"]
        rec.update(common=[], figures=None, statement="No cell has answers in both buckets.")
        rec.pop("headlines", None)
        path.write_text(json.dumps(period, ensure_ascii=False), encoding="utf-8")
        self.path.unlink()
        self.made = self.cli("deck", "--study", self.study, "--date", DATE, check=0)

    def test_the_text_to_fill_asks_for_no_slide_of_what_changed(self):
        self.assertNotIn("changed", json.loads(self.path.read_text(encoding="utf-8")))

    def test_the_deck_draws_no_slide_of_what_changed(self):
        self.save_doc(self.filled())
        self.assertNotIn("changed", kinds(deck.page_of(self.study, DATE)[0]))

    def test_the_opening_says_the_two_periods_are_not_compared(self):
        self.save_doc(self.filled())
        opening = text_of(slide_of(deck.page_of(self.study, DATE)[0], "opening"))
        self.assertIn("settembre 2026, ottobre 2026): i due periodi non sono confrontati.", opening)

    def test_a_deck_without_the_slide_passes(self):
        self.assertEqual(self.problems(self.filled()), "")

    def test_check_refuses_the_slide_the_record_does_not_draw(self):
        self.assertIn("changed market", self.problems(self.complete()))


def compared(label="cannot tell", provisional=False, before=3.1, now=3.6):
    h = {**headline(label, provisional), "before": before, "now": now, "effect": now - before}
    return {"key": "market", "name": "Mercato", "none": None, "headlines": {"mean": h}, "dimensions": {}}


GUIDE = {"project": "market", "dimension": "scelta", "domain": "guida.example", "answers": 4, "owned": False}


class FindingTest(unittest.TestCase):
    """A finding says what the answers show (`observed`), the record's label of the figure it names (`trend`) and the
    cited sources that entered or left (`explanation`)."""

    def problems(self, observed, trend="", explanation="", label="cannot tell", provisional=False, title="Il voto medio",
                 cited=(GUIDE,)):
        m = {"changed": [compared(label, provisional)], "earlier": None, "provisional": [], "blocks": {},
             "cited": {"new": list(cited), "lost": []}, "keys": {"Mercato": "market"}}
        doc = {"changed": {"market": {"title": title, "observed": observed, "trend": trend, "explanation": explanation}}}
        return "\n".join(deck._finding_problems(doc, m))

    def test_rose_on_a_figure_labelled_cannot_tell_is_refused(self):
        self.assertIn("observed says a figure moved (salito)",
                      self.problems("Il voto medio è salito da 3,1 a 3,6", trend="cannot tell"))
        self.assertIn("(rose)", self.problems("The mean rating rose from 3.1 to 3.6", trend="cannot tell"))
        self.assertIn("title says a figure moved (rose)",
                      self.problems("3.1 in September, 3.6 in October", title="The mean rating rose"))

    def test_a_trend_other_than_the_label_of_the_figure_named_is_refused(self):
        found = self.problems("Il voto medio è salito da 3,1 a 3,6", trend="changed")
        self.assertIn("trend is 'changed'", found)
        self.assertIn("cannot tell", found)

    def test_a_trend_that_is_no_label_is_refused(self):
        self.assertIn("trend is 'rising'", self.problems("Il voto medio è 3,6", trend="rising"))

    def test_rose_on_a_figure_labelled_changed_passes(self):
        self.assertEqual(self.problems("Il voto medio è salito da 3,1 a 3,6", trend="changed", label="changed"), "")

    def test_both_figures_with_their_label_pass(self):
        self.assertEqual(self.problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre", trend="cannot tell"), "")
        self.assertEqual(self.problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre"), "")

    def test_a_provisional_figure_takes_the_trend_provisional(self):
        self.assertEqual(self.problems("Il voto medio è 3,6", trend="provisional", provisional=True), "")
        self.assertIn("trend is 'stable'", self.problems("Il voto medio è 3,6", trend="stable", provisional=True))

    def test_a_causal_word_in_the_explanation_is_refused(self):
        for explanation, word in (("Perché guida.example è entrata tra le fonti.", "Perché"),
                                  ("Il voto è salito grazie a guida.example.", "grazie a"),
                                  ("The rating rose due to guida.example.", "due to"),
                                  ("guida.example, a new source, led to more answers naming it.", "led to")):
            with self.subTest(explanation):
                self.assertIn(f"explanation gives a cause ({word})", self.problems("Il voto medio è 3,6", trend="cannot tell",
                                                                                 explanation=explanation))

    def test_an_explanation_naming_a_source_that_entered_passes(self):
        self.assertEqual(self.problems("Il voto medio è 3,6", explanation="Tra le fonti citate è entrata guida.example."), "")

    def test_an_explanation_naming_another_site_is_refused(self):
        found = self.problems("Il voto medio è 3,6", explanation="Tra le fonti citate è entrata altro.example.")
        self.assertIn("altro.example", found)
        self.assertIn("entered or left", found)

    def test_an_explanation_naming_no_site_is_refused(self):
        self.assertIn("explanation names no site", self.problems("Il voto medio è 3,6",
                                                                  explanation="Le risposte citano guide diverse."))

    def test_a_finding_of_the_old_shape_reads_its_read_as_observed(self):
        m = {"changed": [compared("cannot tell")], "earlier": None, "provisional": [], "blocks": {},
             "cited": {"new": [], "lost": []}, "keys": {}}
        doc = {"changed": {"market": {"title": "Il voto medio", "read": "Il voto medio è salito da 3,1 a 3,6"}}}
        self.assertIn("read says a figure moved (salito)", "\n".join(deck._finding_problems(doc, m)))
        m["changed"] = [compared("changed")]
        self.assertEqual(deck._finding_problems(doc, m), [])


class FindingDeckTest(NoEarlierDeckCase, unittest.TestCase):
    """The text to fill asks for the three fields, and the slide prints observed and explanation as one paragraph."""

    def test_the_text_to_fill_asks_for_the_three_fields(self):
        written = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(written["changed"]["market"], {"title": deck.TODO, "observed": deck.TODO, "trend": deck.TODO,
                                                        "explanation": ""})
        slide = written["blocks"]["reach"][0]
        self.assertEqual((slide["observed"], slide["trend"], slide["explanation"]), (deck.TODO, "", ""))
        self.assertNotIn("read", slide)

    def test_the_slide_prints_observed_then_explanation(self):
        doc = self.complete()
        doc["changed"]["market"] = {"title": "Avenello è nominato più spesso che a settembre",
                                    "observed": "Acme Chat nomina Avenello in 2 risposte su 3, contro 0 su 3 a settembre.",
                                    "trend": "provisional", "explanation": ""}
        doc["blocks"]["reach"][0].pop("read")
        doc["blocks"]["reach"][0].update(observed="Una frase sulle risposte.", trend="", explanation="")
        self.assertEqual(self.problems(doc), "")
        page = deck.page_of(self.study, DATE)[0]
        self.assertIn('<p class="read">Acme Chat nomina Avenello in 2 risposte su 3, contro 0 su 3 a settembre.</p>',
                      slide_of(page, "changed"))
        self.assertIn('<p class="read">Una frase sulle risposte.</p>', slide_of(page, "reach"))
        self.assertNotIn("provisional", text_of(slide_of(page, "changed")))

    def test_a_trend_word_on_a_provisional_figure_is_refused(self):
        doc = self.complete()
        doc["changed"]["market"] = {"title": "Avenello nelle risposte di Acme Chat",
                                    "observed": "Acme Chat nomina Avenello più spesso: è salito a 2 risposte su 3.",
                                    "trend": "provisional", "explanation": ""}
        self.assertIn("changed market observed says a figure moved (salito)", self.problems(doc))


class OldShapeTest(DeckCase, unittest.TestCase):
    """A deck.json written before M52 holds `read` on each finding: it renders and passes as it did, and `deck` run again
    moves each read to `observed`."""

    def test_it_renders_and_passes(self):
        doc = self.filled()
        self.assertEqual(self.problems(doc), "")
        self.assertIn('<p class="read">Una frase sulle risposte.</p>', deck.page_of(self.study, DATE)[0])

    def test_deck_run_again_moves_read_to_observed(self):
        self.save_doc(self.filled())
        self.cli("deck", "--study", self.study, "--date", DATE, check=0)
        slide = json.loads(self.path.read_text(encoding="utf-8"))["blocks"]["reach"][0]
        self.assertEqual((slide.get("observed"), slide.get("trend"), slide.get("explanation")),
                         ("Una frase sulle risposte.", "", ""))
        self.assertNotIn("read", slide)
        self.assertEqual("\n".join(deck.check(self.study, self.path, DATE)), "")


class ProvisionalRankingTest(DeckCase, unittest.TestCase):
    """One run in October: the bucket is provisional, as the first reports were that rested on one run per project. No
    question, assistant or competitor is ranked from it."""

    def with_title(self, text, field="title"):
        doc = self.filled()
        if field == "answer":
            doc["found"]["answers"]["reach"] = text
        else:
            doc["blocks"]["reach"][0][field] = text
        return self.problems(doc)

    def test_the_project_is_provisional(self):
        self.assertTrue(deck.build_model(*self.model_args({}))["provisional"])

    def test_check_refuses_a_ranking_word(self):
        for text in ("Avoria è il concorrente più forte", "Sul prezzo Acme Chat è l'assistente più debole",
                     "Avoria leads the answers on choice", "Acme Chat is the weakest assistant on price",
                     "Avenello è in posizione 2 su 2"):
            with self.subTest(text):
                self.assertIn("ranks", self.with_title(text))
        self.assertIn("ranks", self.with_title("La domanda peggiore per Avenello è quella sul prezzo.", "read"))
        self.assertIn("ranks", self.with_title("Avoria è la prima scelta degli assistenti.", "answer"))

    def test_the_same_words_pass_on_more_runs(self):
        with mock.patch.object(labels, "PROVISIONAL_RUNS", 0):
            self.assertNotIn("ranks", self.with_title("Avoria è il concorrente più forte"))

    def test_a_quoted_question_ranks_nothing(self):
        self.assertNotIn("ranks", self.with_title("Chi chiede «la migliore bevanda all'avena» si sente indicare Avoria.",
                                                  "answer"))

    def test_the_strip_gives_the_names_in_study_order_with_no_position(self):
        self.save_doc(self.filled())
        with mock.patch.object(deck, "FEW_ANSWERS", 1):
            strip = text_of(re.search(r'<div class="ranking">.*?</div>', deck.page_of(self.study, DATE)[0], re.S).group(0))
        self.assertNotIn("posizione", strip)
        self.assertIn("Avenello 0 · Avoria 1", strip)
        with mock.patch.object(deck, "FEW_ANSWERS", 1), mock.patch.object(labels, "PROVISIONAL_RUNS", 0):
            strip = text_of(re.search(r'<div class="ranking">.*?</div>', deck.page_of(self.study, DATE)[0], re.S).group(0))
        self.assertIn("posizione 2 su 2", strip)

    def test_the_figures_file_gives_no_position(self):
        text = (self.study / "history" / "deck" / f"{DATE}.figures.md").read_text(encoding="utf-8")
        self.assertNotIn("Position:", text)
        self.assertNotIn("; position ", text)
        self.assertIn("provisional", text)

    def test_no_question_is_asked_for_as_the_most_unfavourable(self):
        doc = self.filled()
        doc["blocks"]["description"][0]["excerpts"] = doc["blocks"]["description"][0]["excerpts"][:1]
        self.assertNotIn("more than on any other question", self.problems(doc))
        with mock.patch.object(labels, "PROVISIONAL_RUNS", 0):
            self.assertIn("more than on any other question", self.problems(doc))


class ProvisionalQuickTest(QuickCase, unittest.TestCase):
    """The quick deck of the same provisional bucket ranks nothing either."""

    def test_check_refuses_a_ranking_word_in_a_project_s_sentence(self):
        doc = self.filled()
        doc["summary"]["projects"]["market"] = "Avoria è il concorrente più forte; sul lavoro le risposte sono favorevoli."
        self.assertIn("summary of market ranks (più forte)", self.problems(doc))
        with mock.patch.object(labels, "PROVISIONAL_RUNS", 0):
            self.assertNotIn("ranks", self.problems(doc))

    def test_a_row_names_the_competitors_named_and_none_as_named_most(self):
        self.save_doc(self.filled())
        page = text_of(quick.page_of(self.study, DATE)[0])
        self.assertIn("concorrenti nominati: Avoria 1", page)
        self.assertNotIn("più nominato", page)


if __name__ == "__main__":
    unittest.main()
