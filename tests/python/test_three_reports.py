"""Three consecutive periods on a fictional history, each recorded by its deck: a reworded question in the second
period, a criteria change and an added model in the third (DEVPLAN M2, done when)."""

import unittest

from fixtures import GEM, GPT, NEW, StudyCase, project, weekly
from test_detect import ADOPTED, NEW_TEXT, OLD_TEXT, edited
from test_history import CHEAPER, NOV, OCT, runs

PRICE = "Quanto costa il latte d'avena Avenello rispetto al latte vaccino?"
DEC = weekly("2026-12-07", 4)
CHEAPER_PRICE = {("prezzo-1", GEM): (CHEAPER, 4, "positive", ["https://prezzi.example/avena"])}


def first_two_reports(case):
    """The study adopted, then its October and November periods recorded."""
    case.adopt(at=ADOPTED)
    case.answer_operator()
    case.ingest_all(runs(OCT, 9101))
    case.detect(project(), "2026-10-31T12:00:00Z")
    case.publish("2026-10-31")

    # salute-2 is reworded in Sentl between the second and third November run.
    case.detect(edited(text=NEW_TEXT), "2026-11-30T12:00:00Z")
    case.ingest_all(runs(NOV[:2], 9201, overrides=CHEAPER_PRICE)
                    + runs(NOV[2:], 9203, overrides=CHEAPER_PRICE, texts={"salute-2": NEW_TEXT}))
    case.publish("2026-11-30")


def december_runs():
    """The December runs: Zenith Answer answers from the second one on."""
    return (runs(DEC[:1], 9301, overrides=CHEAPER_PRICE, texts={"salute-2": NEW_TEXT})
            + runs(DEC[1:], 9302, overrides=CHEAPER_PRICE, texts={"salute-2": NEW_TEXT}, models=[GPT, GEM, NEW]))


def third_report(case):
    """The December period: prezzo-1's rubric is rewritten and Zenith Answer added after the
    first December run."""
    case.detect(edited(text=NEW_TEXT, rubric="Prezzo corretto, con la fonte del listino", add_model=NEW),
                "2026-12-31T12:00:00Z")
    case.ingest_all(december_runs())
    case.publish("2026-12-31")


class ThreeReportsTest(StudyCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        first_two_reports(self)
        third_report(self)

    def headlines(self, date):
        return self.period_file(date)["record"]["brand"]["headlines"]

    def test_every_period_is_final_and_compares_with_the_one_before(self):
        entries = self.read("history/reports.json")
        self.assertEqual([(e["date"], e["status"], e["previous"]) for e in entries],
                         [("2026-10-31", "final", None), ("2026-11-30", "final", "2026-10-31"),
                          ("2026-12-31", "final", "2026-11-30")])

    def test_each_period_is_its_calendar_month_and_records_the_month_before(self):
        months = [("2026-10-31", "2026-10-01", "2026-11-01"), ("2026-11-30", "2026-11-01", "2026-12-01"),
                  ("2026-12-31", "2026-12-01", "2027-01-01")]
        for date, start, end in months:
            self.assertEqual(self.period_file(date)["bucket"],
                             {"size": "month", "start": f"{start}T00:00:00Z", "end": f"{end}T00:00:00Z"})
        self.assertIsNone(self.period_file("2026-10-31")["previous"])
        first = self.period_file("2026-10-31")["record"]["brand"]
        self.assertEqual((first["before"]["cells"], first["figures"]), ([], None))
        self.assertEqual([self.period_file(d)["record"]["brand"]["before"]["period"] for d in ("2026-11-30", "2026-12-31")],
                         ["2026-10-31", "2026-11-30"])

    def test_the_second_period_states_the_price_move_and_the_reworded_question(self):
        prezzo = self.headlines("2026-11-30")["dimensions"]["prezzo"]["mean"]
        self.assertEqual((prezzo["before"], prezzo["now"]), (2.5, 3.5))
        self.assertEqual(self.period_file("2026-11-30")["design_changes"], [{"project": "brand", "change": "reworded", "question": "salute-2",
                                                "text": NEW_TEXT, "previous_text": OLD_TEXT, "since": "2026-11-16"}])

    def test_the_third_period_states_the_criteria_and_the_added_assistant(self):
        changes = self.period_file("2026-12-31")["design_changes"]
        self.assertEqual(sorted(changes, key=lambda c: c["change"]), [
            {"project": "brand", "change": "criteria", "question": "prezzo-1", "text": PRICE, "since": "2026-12-14"},
            {"project": "brand", "change": "models", "added": [NEW], "removed": [], "basis": [GPT, GEM]}])

    def test_the_third_period_compares_with_november_and_leaves_prezzo_out(self):
        # prezzo-1 is judged under new criteria in December: no cell of it is common to both months.
        p = self.period_file("2026-12-31")
        self.assertNotIn("prezzo-1", {c["question"] for c in p["record"]["brand"]["common"]})
        self.assertEqual(sorted(self.headlines("2026-12-31")["dimensions"]), ["salute"])
        self.assertEqual(p["versions"], {"brand": [2, 3, 3, 3]})
        self.assertEqual(p["projects"]["brand"]["dimensions"]["prezzo"]["total"]["expected"], 3 * 3)


if __name__ == "__main__":
    unittest.main()
