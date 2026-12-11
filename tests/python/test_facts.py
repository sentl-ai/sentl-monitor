"""Dated facts (DEVPLAN M50): a fact holds from `valid_from` to `valid_to`, each run is read against the fact that held
on the day it started, an outdated term stated only beside a phrase marking it as past counts as the current fact, and
`fact` records a fact's check against its source page without changing what the fact says."""

import copy
import json
import unittest

from fixtures import GEM, GPT, PRICE_Q, StudyCase, weekly
from sentlmon import common, deck, facts, insights
from test_deck import DeckCase
from test_insights_period import CURRENT, OCT, OUTDATED, InsightCase, rows
from test_replace import CHANGE, DATE, ReplaceCase

PEOPLE_IT = {"facts": [{"fact": "La direttrice è Anna Bianchi", "current": ["Anna Bianchi"], "outdated": ["Mario Rossi"]}]}
PEOPLE_EN = {"facts": [{"fact": "The head of sales is Anna Bell", "current": ["Anna Bell"], "outdated": ["Mark Ross"]}]}
PRICE = {"facts": [{"fact": "Il prezzo al litro è 2,10 €", "current": ["2,10 €"], "outdated": ["1,90 €"]}]}
EARLIER = {"fact": "Il prezzo al litro è 1,90 €", "source": "https://avenello.example/prezzi", "date": "2026-06-01",
           "current": ["1,90 €"], "outdated": ["1,70 €"]}
LATER = {"fact": "Il prezzo al litro è 2,10 € da ottobre", "source": "https://avenello.example/prezzi",
         "date": "2026-10-01", "current": ["2,10 €"], "outdated": ["1,90 €"]}


def kind(answer, question, lang):
    return insights.classify(answer, insights.fact_terms(question, lang=lang))


class FormerPhraseTest(unittest.TestCase):
    """The outdated term next to a phrase marking it as past, in the same sentence, states the current fact."""

    def test_italian(self):
        for answer in ("Mario Rossi ha lasciato l'azienda nel 2025; oggi la guida Anna Bianchi.",
                       "L'ex direttore Mario Rossi ha fondato un'altra azienda.",
                       "In passato l'azienda era guidata da Mario Rossi.",
                       "Mario Rossi non è più il direttore."):
            with self.subTest(answer):
                self.assertEqual(kind(answer, PEOPLE_IT, "it"), "current_only")
        self.assertEqual(kind("Il direttore è Mario Rossi.", PEOPLE_IT, "it"), "outdated_only")
        self.assertEqual(kind("Costava 1,90 €, ora costa 2,10 € al litro.", PRICE, "it"), "both")
        self.assertEqual(kind("Fino a marzo 2026 costava 1,90 €.", PRICE, "it"), "current_only")

    def test_english(self):
        for answer in ("Mark Ross has left the company; the head of sales is Anna Bell.",
                       "Former head of sales Mark Ross now runs a bakery.",
                       "Mark Ross was the head of sales until March 2026.",
                       "Mark Ross is no longer with the company."):
            with self.subTest(answer):
                self.assertEqual(kind(answer, PEOPLE_EN, "en"), "current_only")
        self.assertEqual(kind("The head of sales is Mark Ross.", PEOPLE_EN, "en"), "outdated_only")

    def test_the_window_is_the_sentence(self):
        self.assertEqual(kind("The head of sales is Mark Ross. The former owner sold the firm.", PEOPLE_EN, "en"),
                         "outdated_only")
        self.assertEqual(kind("Mark Ross has left the company. Ask Mark Ross for a quote.", PEOPLE_EN, "en"),
                         "outdated_only")

    def test_the_phrases_are_those_of_the_answers_language_every_list_when_it_has_none(self):
        self.assertEqual(kind("Mario Rossi ha lasciato l'azienda.", PEOPLE_IT, "en"), "outdated_only")
        self.assertEqual(kind("Mario Rossi ha lasciato l'azienda.", PEOPLE_IT, None), "current_only")
        self.assertEqual(kind("Mario Rossi ha lasciato l'azienda.", PEOPLE_IT, "de"), "current_only")

    def test_a_fact_adds_its_own_phrases(self):
        own = copy.deepcopy(PEOPLE_IT)
        own["facts"][0]["former"] = ["è in pensione"]
        self.assertEqual(kind("Mario Rossi è in pensione.", PEOPLE_IT, "it"), "outdated_only")
        self.assertEqual(kind("Mario Rossi è in pensione.", own, "it"), "current_only")


class FormerPhrasePeriodTest(InsightCase, unittest.TestCase):
    """The period's counts, the facts row and the pages behind the old term read the phrase alike."""

    def check(self, past, plain):
        self.ingest_market(9101, OCT[0], rows(price=((past, 4, ["https://storia.example/avena"]),
                                                     (plain, 2, ["https://prezzi.example/avena"]))))
        self.build("2026-10-31")
        total = self.question("2026-10-31", "prezzo", PRICE_Q)["facts"]["total"]
        self.assertEqual((total["current_only"], total["outdated_only"], total["both"]), (1, 1, 0))
        folder, _, study, period, _ = deck.load(self.study, "2026-10-31")
        [row] = deck.build_model(folder, study, period, {})["blocks"]["facts"]["questions"]
        self.assertEqual((row["current"], row["outdated"]), (1, 1))
        self.assertEqual((set(row["sites"]["new"]), set(row["sites"]["old"])), ({"storia.example/avena"},
                                                                               {"prezzi.example/avena"}))

    def test_italian(self):
        self.check("Avenello costava 1,90 € fino a settembre 2026; oggi costa 2,10 €.", "Avenello costa 1,90 € al litro.")

    def test_english(self):
        study = self.read("study.json")
        study["market"]["language"] = "en"
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        self.check("Avenello used to cost 1,90 € a litre; today it costs 2,10 €.", "Avenello costs 1,90 € a litre.")


def set_facts(case, *found, project=0, question=0):
    study = case.read("study.json")
    study["projects"][project]["dimensions"][0]["questions"][question]["facts"] = [copy.deepcopy(f) for f in found]
    (case.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")


class DatedFactTest(InsightCase, unittest.TestCase):
    """Each run is read against the fact that held on the day it started, in UTC."""

    def test_a_fact_starting_inside_the_period_applies_from_its_first_day(self):
        set_facts(self, {**EARLIER, "valid_to": "2026-10-09"}, {**LATER, "valid_from": "2026-10-10"})
        self.ingest_market(9101, OCT[0], rows())
        self.ingest_market(9102, OCT[1], rows())
        self.build("2026-10-31")
        found = self.question("2026-10-31", "prezzo", PRICE_Q)["facts"]
        # 5 October reads 1,90 € as current and 2,10 € as neither; 12 October reads 2,10 € as current, 1,90 € as old.
        self.assertEqual(found["total"], {"given": 4, "stating": 3, "current_only": 2, "outdated_only": 1, "both": 0,
                                          "current_share": 2 / 3})
        self.assertEqual([(r["run_id"], r["total"]["current_only"], r["total"]["outdated_only"]) for r in found["runs"]],
                         [(9101, 1, 0), (9102, 1, 1)])
        self.assertEqual(found["held"], [{"fact": EARLIER["fact"], "valid_to": "2026-10-09", "runs": [9101]},
                                         {"fact": LATER["fact"], "valid_from": "2026-10-10", "runs": [9102]}])
        self.assertIn("Facts read", self.material())

    def test_the_bucket_before_reads_its_own_fact(self):
        set_facts(self, {**EARLIER, "valid_to": "2026-09-30"}, {**LATER, "valid_from": "2026-10-01"})
        for n, at in enumerate(weekly("2026-09-07", 2) + OCT[:2]):
            self.ingest_market(9091 + n, at, rows())
        self.build("2026-10-31")
        september = self.period_file("2026-09-30")["projects"]["market"]["dimensions"]["prezzo"]["questions"]
        self.assertEqual(september["prezzo-1"]["facts"]["terms"], {"current": ["1,90 €"], "outdated": ["1,70 €"]})
        self.assertEqual(september["prezzo-1"]["facts"]["total"]["current_share"], 1.0)
        october = self.question("2026-10-31", "prezzo", PRICE_Q)["facts"]
        self.assertEqual(october["terms"], {"current": ["2,10 €"], "outdated": ["1,90 €"]})
        self.assertEqual(october["total"]["current_share"], 0.5)
        # The answer stating 1,90 € states September's fact and October's old price.
        figure = self.period_file("2026-10-31")["record"]["market"]["figures"]["project"]["current"]
        self.assertEqual((figure["before"], figure["now"]), (1.0, 0.0))

    def test_a_run_s_day_is_its_start_in_utc(self):
        self.assertEqual(facts.run_day({"started_at": "2026-10-09T23:30:00-02:00"}), "2026-10-10")
        self.assertEqual(facts.run_day({"started_at": "2026-10-10T00:30:00+02:00"}), "2026-10-09")

    def test_a_fact_with_no_dates_holds_always(self):
        self.assertEqual(facts.held({"facts": [EARLIER]}, "1999-01-01"), [EARLIER])
        dated = {**LATER, "valid_from": "2026-10-01", "valid_to": "2026-10-31"}
        self.assertEqual([facts.holds(dated, d) for d in ("2026-09-30", "2026-10-01", "2026-10-31", "2026-11-01")],
                         [False, True, True, False])

    def test_a_date_that_is_not_a_day_stops_the_period(self):
        set_facts(self, {**LATER, "valid_from": "ottobre"})
        self.ingest_market(9101, OCT[0], rows())
        proc = self.build("2026-10-31", check=2)
        self.assertIn("valid_from", proc.stderr)
        self.assertIn("ottobre", proc.stderr)


class ContinuedFactsTest(ReplaceCase, unittest.TestCase):
    """Under `continue` the replaced project's fact holds before the replacement and the successor's from it (M44)."""

    def setUp(self):
        super().setUp()
        self.replace("continue", "--date", CHANGE)
        later = {"fact": "Il prezzo al litro è 2,30 € da ottobre", "source": "https://avenello.example/listino",
                 "date": "2026-10-19", "current": ["2,30 €"], "outdated": ["2,10 €"]}
        study = self.read("study.json")
        successor = next(p for p in study["projects"] if p["key"] == "successor")
        successor["dimensions"][0]["questions"][0]["facts"] = [later]
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        self.build(DATE)

    def test_each_fact_holds_on_its_side_of_the_replacement(self):
        [dims] = [dims for p, dims in common.measured(self.read("study.json"), self.period_file(DATE))
                  if p["key"] == "successor"]
        [price] = [q for d in dims for q in d["questions"] if q["text"] == PRICE_Q]
        self.assertEqual([(f["fact"], f.get("valid_from"), f.get("valid_to")) for f in price["facts"]],
                         [("Il prezzo al litro è 2,10 € dal 2026", None, "2026-10-18"),
                          ("Il prezzo al litro è 2,30 € da ottobre", CHANGE, None)])
        # The old study.json is never changed.
        market = next(p for p in self.read("study.json")["projects"] if p["key"] == "market")
        self.assertNotIn("valid_to", market["dimensions"][0]["questions"][0]["facts"][0])

    def test_the_answers_are_read_against_the_fact_of_their_day(self):
        scope = self.period_file(DATE)["projects"]["successor"]["dimensions"]["prezzo-2"]["questions"]["prezzo-2-1"]
        # The old project's answers: 1,90 € old, 2,10 € current; the successor's 2,10 € old against 2,30 €.
        self.assertEqual(scope["facts"]["total"], {"given": 8, "stating": 8, "current_only": 2, "outdated_only": 6,
                                                   "both": 0, "current_share": 0.25})

    def test_the_deck_does_not_call_them_two_facts(self):
        m = self.model()
        [row] = m["blocks"]["facts"]["questions"]
        self.assertEqual(row["claims"], 1)
        self.assertEqual(deck._one_fact(m), [])


class FactCommandTest(InsightCase, unittest.TestCase):
    """`fact` records that a fact's source page was read, or what it says against the fact; the fact stays as written."""

    def price(self):
        return self.read("study.json")["projects"][0]["dimensions"][0]["questions"][0]

    def fact(self, *args, check=0, at="2026-12-11T10:00:00Z"):
        return self.cli("fact", "--study", self.study, *args, check=check, at=at)

    def test_verified_sets_the_day_and_nothing_else(self):
        before = self.price()["facts"][0]
        self.fact("--question", "prezzo-1", "--verified", "2026-12-11")
        after = self.price()["facts"][0]
        self.assertEqual(after, {**before, "verified_at": "2026-12-11"})
        text = (self.study / "study.json").read_text(encoding="utf-8")
        self.assertEqual(text, json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n")

    def test_a_conflict_is_appended_with_its_day_and_source(self):
        before = self.price()["facts"][0]
        self.fact("--question", "prezzo-1", "--conflict", "La pagina indica 2,30 € al litro",
                  "--source", "https://avenello.example/prezzi")
        self.fact("--question", "prezzo-1", "--conflict", "Il listino indica 2,20 €", "--source", "https://listino.example/a")
        after = self.price()["facts"][0]
        self.assertEqual(after["conflicts"], [
            {"date": "2026-12-11", "text": "La pagina indica 2,30 € al litro", "source": "https://avenello.example/prezzi"},
            {"date": "2026-12-11", "text": "Il listino indica 2,20 €", "source": "https://listino.example/a"}])
        self.assertEqual({k: v for k, v in after.items() if k != "conflicts"}, before)

    def test_the_fact_holding_on_the_day_is_the_one_recorded(self):
        set_facts(self, {**EARLIER, "valid_to": "2026-09-30"}, {**LATER, "valid_from": "2026-10-01"})
        self.fact("--question", "prezzo-1", "--verified", "2026-12-11")
        self.fact("--question", "prezzo-1", "--conflict", "La pagina indica 2,30 €", "--source", "https://avenello.example/p")
        first, second = self.price()["facts"]
        self.assertNotIn("verified_at", first)
        self.assertNotIn("conflicts", first)
        self.assertEqual(second["verified_at"], "2026-12-11")
        self.assertEqual(len(second["conflicts"]), 1)
        self.fact("--question", "prezzo-1", "--verified", "2026-09-01")
        self.assertEqual(self.price()["facts"][0]["verified_at"], "2026-09-01")

    def test_refusals_exit_2_and_change_nothing(self):
        before = (self.study / "study.json").read_text(encoding="utf-8")
        for args, expected in ((("--question", "nessuna", "--verified", "2026-12-11"), "nessuna"),
                               (("--question", "scelta-1", "--verified", "2026-12-11"), "no fact"),
                               (("--question", "prezzo-1", "--verified", "11/12/2026"), "YYYY-MM-DD"),
                               (("--question", "prezzo-1", "--conflict", "La pagina indica 2,30 €"), "--source"),
                               (("--question", "prezzo-1", "--conflict", " ", "--source", "https://a.example/"), "conflict"),
                               (("--question", "prezzo-1", "--verified", "2026-12-11", "--source", "https://a.example/"),
                                "--source")):
            with self.subTest(args):
                proc = self.fact(*args, check=2)
                self.assertIn(expected, proc.stderr)
        self.assertEqual((self.study / "study.json").read_text(encoding="utf-8"), before)
        set_facts(self, {**LATER, "valid_from": "2026-10-01"})
        before = (self.study / "study.json").read_text(encoding="utf-8")
        self.assertIn("2026-09-01", self.fact("--question", "prezzo-1", "--verified", "2026-09-01", check=2).stderr)
        self.assertEqual((self.study / "study.json").read_text(encoding="utf-8"), before)


class FactsOnTheDeckTest(DeckCase, unittest.TestCase):

    def test_a_conflict_or_a_verification_changes_nothing_in_the_deck(self):
        self.save_doc(self.filled())
        page = deck.page_of(self.study, "2026-10-31")[0]
        figures = (self.study / "history" / "deck" / "2026-10-31.figures.md").read_text(encoding="utf-8")
        self.cli("fact", "--study", self.study, "--question", "prezzo-1", "--verified", "2026-10-30", check=0)
        self.cli("fact", "--study", self.study, "--question", "prezzo-1", "--conflict", "La pagina indica 2,30 €",
                 "--source", "https://avenello.example/prezzi", check=0)
        self.cli("deck", "--study", self.study, "--date", "2026-10-31", check=0)
        self.assertEqual(deck.page_of(self.study, "2026-10-31")[0], page)
        self.assertEqual((self.study / "history" / "deck" / "2026-10-31.figures.md").read_text(encoding="utf-8"), figures)

    def test_two_facts_on_a_question_pass_when_their_days_do_not_overlap(self):
        study = self.read("study.json")
        price = study["projects"][0]["dimensions"][0]["questions"][0]
        price["facts"].append({**price["facts"][0], "fact": "Il prezzo al litro è 2,30 € dal 2027", "current": ["2,30 €"],
                               "outdated": ["2,10 €"], "valid_from": "2027-01-01"})
        price["facts"][0]["valid_to"] = "2026-12-31"
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertNotIn("holds 2 facts", self.problems(self.filled()))


if __name__ == "__main__":
    unittest.main()
