"""M54: the title of a slide of what changed says what the comparison shows for the figures it gives, in a word of their
label, and the figures file gives each bucket's runs so a title can say why a comparison cannot be read yet."""

import unittest
from unittest import mock

from sentlmon import deck
from test_deck import DATE
from test_deck_catalogue import compared
from test_deck_trend import SEPTEMBER, SEPTEMBER_RUN, NoEarlierDeckCase
from test_insights_period import OCT, InsightCase, rows


def state_problems(title, label="cannot tell", provisional=False, observed="Una frase.", lang="it", runs=(1, 3)):
    """What check says of a slide of what changed whose mean is 3.1 in September and 3.6 in October."""
    c = {**compared(label, provisional), "runs": {"before": runs[0], "bucket": runs[1]},
         "before": {"size": "month", "start": "2026-09-01T00:00:00Z", "end": "2026-10-01T00:00:00Z"},
         "bucket": {"size": "month", "start": "2026-10-01T00:00:00Z", "end": "2026-11-01T00:00:00Z"}}
    m = {"changed": [c], "earlier": None, "provisional": [], "blocks": {}, "cited": {"new": [], "lost": []},
         "keys": {"Mercato": "market"}}
    trend = "provisional" if provisional else label
    doc = {"changed": {"market": {"title": title, "observed": observed, "trend": trend, "explanation": ""}}}
    return "\n".join(deck._finding_problems(doc, m) + deck._state_problems(doc, m, lang))


class RunsLineTest(NoEarlierDeckCase, unittest.TestCase):
    """September and October hold one run each."""

    def test_the_figures_file_gives_each_bucket_s_runs(self):
        text = (self.study / "history" / "deck" / f"{DATE}.figures.md").read_text(encoding="utf-8")
        self.assertIn("- runs compared: September 2026: 1 run; October 2026: 1 run", text)


class TwoOctoberRunsCase(NoEarlierDeckCase):
    """September holds one run and October two."""

    def setUp(self):
        InsightCase.setUp(self)
        patcher = mock.patch.object(deck, "MIN_ANSWERS", 1)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.ingest_market(9100, SEPTEMBER_RUN, SEPTEMBER)
        self.ingest_market(9101, OCT[0], rows())
        self.ingest_market(9102, OCT[1], rows())
        self.build(DATE)
        self.made = self.cli("deck", "--study", self.study, "--date", DATE, check=0)
        self.path = self.study / "reports" / f"{DATE}.deck.json"


class PluralRunsTest(TwoOctoberRunsCase, unittest.TestCase):

    def test_a_bucket_of_two_runs_says_runs(self):
        text = (self.study / "history" / "deck" / f"{DATE}.figures.md").read_text(encoding="utf-8")
        self.assertIn("- runs compared: September 2026: 1 run; October 2026: 2 runs", text)


class MissingStateTest(unittest.TestCase):
    """A title that gives figures says what the comparison shows for them."""

    def test_two_figures_and_no_word_of_their_state_are_refused(self):
        found = state_problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre", provisional=True)
        self.assertIn("changed market title gives figures and does not say what the comparison shows", found)
        self.assertIn("provisional", found)
        self.assertIn("provvisorio", found)
        self.assertIn("September 2026: 1 run; October 2026: 3 runs", found)
        self.assertIn("cannot tell", state_problems("The mean rating is 3.1 in September and 3.6 in October", lang="en"))

    def test_a_title_with_no_figure_needs_no_word(self):
        self.assertEqual(state_problems("Il voto medio di Avenello", provisional=True), "")

    def test_a_provisional_title_passes_with_a_word_of_its_state(self):
        for title, lang in (("Il voto medio è 3,1 a settembre e 3,6 a ottobre, un dato provvisorio", "it"),
                            ("Il voto medio è 3,1 a settembre e 3,6 a ottobre: con una sola rilevazione a settembre "
                             "non si può dire", "it"),
                            ("Mean rating 3.1 in September, 3.6 in October, a gap one September run cannot confirm", "en"),
                            ("Mean rating 3.1 in September and 3.6 in October, provisional", "en")):
            with self.subTest(title):
                self.assertEqual(state_problems(title, provisional=True, lang=lang), "")

    def test_each_label_passes_with_its_own_word(self):
        for title, label in (("Il voto medio è salito da 3,1 a 3,6", "changed"),
                             ("The mean rating changed, from 3.1 to 3.6", "changed"),
                             ("Il voto medio è stabile: 3,1 a settembre, 3,6 a ottobre", "stable"),
                             ("The mean rating held: 3.1 in September, 3.6 in October", "stable"),
                             ("Il voto medio è 3,1 a settembre e 3,6 a ottobre: non si può dire se è cambiato",
                              "cannot tell"),
                             ("Mean rating 3.1 in September, 3.6 in October: the runs cannot tell whether it rose",
                              "cannot tell")):
            with self.subTest(title):
                found = state_problems(title, label=label)
                self.assertNotIn("does not say what the comparison shows", found)
                self.assertNotIn("a word for", found)


class ContradictionTest(unittest.TestCase):
    """A word of a state the label is not is refused, in the title and in observed."""

    def test_a_provisional_figure_refuses_stable_and_changed(self):
        for title, word in (("Il voto medio è stabile: 3,1 a settembre, 3,6 a ottobre", "stabile"),
                            ("The mean rating is stable at 3.1 and 3.6", "stable"),
                            ("The mean rating held: 3.1 in September, 3.6 in October", "held"),
                            ("Il voto medio è cambiato: 3,1 a settembre, 3,6 a ottobre", "cambiato"),
                            ("The mean rating changed: 3.1 in September, 3.6 in October", "changed")):
            with self.subTest(title):
                found = state_problems(title, provisional=True)
                self.assertIn(f"changed market title says {word!r}", found)
                self.assertIn('labels the figure it names "provisional"', found)

    def test_a_direction_on_a_provisional_figure_stays_refused(self):
        self.assertIn("says a figure moved (sale)",
                      state_problems("Il voto medio sale da 3,1 a 3,6, un dato provvisorio", provisional=True))
        self.assertIn("says a figure moved (rose)",
                      state_problems("The mean rating rose from 3.1 to 3.6, provisional", provisional=True, lang="en"))

    def test_provisional_on_a_figure_labelled_cannot_tell_is_refused(self):
        found = state_problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre, un dato provvisorio")
        self.assertIn("changed market title says 'provvisorio'", found)
        self.assertIn('labels the figure it names "cannot tell"', found)

    def test_cannot_tell_on_a_figure_labelled_stable_is_refused(self):
        self.assertIn("says 'non si può dire'",
                      state_problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre: non si può dire", label="stable"))

    def test_stable_on_a_figure_labelled_changed_is_refused(self):
        self.assertIn("says 'stable'", state_problems("The mean rating is stable, 3.1 then 3.6", label="changed",
                                                      lang="en"))

    def test_a_word_of_another_state_in_observed_is_refused(self):
        found = state_problems("Il voto medio di Avenello", provisional=True,
                               observed="Il voto medio è rimasto invariato, 3,1 e 3,6.")
        self.assertIn("changed market observed says 'rimasto invariato'", found)

    def test_a_direction_inside_a_clause_of_cannot_tell_passes(self):
        self.assertEqual(state_problems("Mean rating 3.1 in September, 3.6 in October: the runs cannot tell whether it rose",
                                        provisional=True, lang="en"), "")
        self.assertEqual(state_problems("Il voto medio è 3,1 a settembre e 3,6 a ottobre: non si può dire se è salito",
                                        provisional=True), "")


class CannotBeComparedTest(unittest.TestCase):
    """"Cannot (yet) be compared" and "non si può (ancora) confrontare" are words of cannot tell, as "cannot tell" is."""

    EN = "Avenello: 51% favourable in October, 49% in November; the two months cannot be compared yet"
    IT = "Avenello: favorevoli 51% a ottobre e 49% a novembre; i due mesi non si possono ancora confrontare"

    def test_the_titles_pass_on_a_provisional_and_a_cannot_tell_figure(self):
        for title, lang in ((self.EN, "en"), (self.IT, "it")):
            for label, provisional in (("cannot tell", True), ("cannot tell", False)):
                with self.subTest(title=title, provisional=provisional):
                    found = state_problems(title, label=label, provisional=provisional, lang=lang)
                    self.assertNotIn("does not say what the comparison shows", found)
                    self.assertNotIn("a word for", found)
                    self.assertNotIn("says '", found)

    def test_each_form_is_a_word_of_cannot_tell(self):
        for text in ("The figures cannot be compared", "The figures cannot yet be compared", "The figures can't be compared",
                     "The figures can't yet be compared", "The figures can not be compared yet",
                     "Le cifre non si può confrontare", "Le cifre non si può ancora confrontare",
                     "Le cifre non si possono confrontare", "Le cifre non si possono ancora confrontare"):
            with self.subTest(text):
                self.assertTrue(deck.STATE_WORD[deck.labels.CANNOT_TELL].search(text))

    def test_the_titles_are_refused_on_a_changed_or_a_stable_figure(self):
        for label in ("changed", "stable"):
            for title, lang, word in ((self.EN, "en", "cannot be compared"),
                                      (self.IT, "it", "non si possono ancora confrontare")):
                with self.subTest(label=label, title=title):
                    found = state_problems(title, label=label, lang=lang)
                    self.assertIn(f"says {word!r}", found)
                    self.assertIn(f'labels the figure it names "{label}"', found)

    def test_a_direction_inside_the_clause_passes(self):
        self.assertEqual(state_problems("Mean rating 3.1 in September, 3.6 in October: the two months cannot be "
                                        "compared yet whether it rose", provisional=True, lang="en"), "")


class RunCountTest(unittest.TestCase):
    """A count of runs in the text of a slide of what changed is one of the two buckets' counts."""

    def test_a_bucket_s_count_passes(self):
        for title in ("Il voto medio è 3,1 a settembre e 3,6 a ottobre: una sola rilevazione a settembre non basta a dirlo",
                      "Il voto medio è 3,1 e 3,6, un dato provvisorio: 1 run a settembre e 3 a ottobre",
                      "Il voto medio è 3,1 e 3,6, un dato provvisorio con 3 rilevazioni a ottobre",
                      "Mean rating 3.1 and 3.6, a gap one September run cannot confirm",
                      "Il voto medio è 3,1 e 3,6, provvisorio: 2 run o meno",
                      "Mean rating 3.1 and 3.6, provisional: 2 runs or fewer"):
            with self.subTest(title):
                self.assertEqual(state_problems(title, provisional=True), "")

    def test_a_count_no_bucket_holds_is_refused(self):
        found = state_problems("Il voto medio è 3,1 e 3,6, un dato provvisorio con 2 rilevazioni a settembre",
                               provisional=True)
        self.assertIn("changed market title gives 2 runs", found)
        self.assertIn("September 2026: 1 run; October 2026: 3 runs", found)
        self.assertIn("gives 4 runs", state_problems("Mean rating 3.1 and 3.6, provisional: 4 runs in October",
                                                     provisional=True, lang="en"))


class StateDeckTest(NoEarlierDeckCase, unittest.TestCase):
    """The whole check, on September and October of one run each: every figure is provisional."""

    def with_title(self, title, observed="Acme Chat nomina Avenello in 2 risposte su 3, contro 0 su 3 a settembre."):
        doc = self.complete()
        doc["changed"]["market"] = {"title": title, "observed": observed, "trend": "provisional", "explanation": ""}
        return self.problems(doc)

    def test_two_figures_and_nothing_else_are_refused(self):
        found = self.with_title("Avenello è nominato nel 33% delle risposte a settembre e nel 67% a ottobre")
        self.assertIn("changed market title gives figures and does not say what the comparison shows", found)
        self.assertIn("September 2026: 1 run; October 2026: 1 run", found)

    def test_a_short_italian_title_with_its_reason_passes(self):
        self.assertEqual(self.with_title("Avenello nominato nel 33% a settembre, nel 67% a ottobre: con una sola "
                                         "rilevazione per mese non si può dire"), "")

    def test_a_run_named_first_ranks_nothing(self):
        self.assertEqual(self.with_title("Avenello: nominato nel 33% a settembre e nel 67% a ottobre, dato provvisorio",
                                         observed="Ottobre ha solo la prima rilevazione del mese, settembre solo "
                                                  "l'ultima rilevazione."), "")


if __name__ == "__main__":
    unittest.main()
