"""DEVPLAN M51: an answer bearing marks of both the subject and a namesake is `mixed`, counted as the weighing assigns it, and the answers
whose score their text contradicts are listed for the operator with the judge's report."""

import copy
import json
import unittest

from fixtures import GEM, GPT, HOME, NAMESAKE, PRICE_Q, WORK_Q
from test_insights_period import CURRENT, OCT, OUTDATED, InsightCase, rows

from sentlmon.common import domain_of
from sentlmon.period import Reader

DATE = "2026-10-31"
# A run of the bucket before, September, which a first report rebuilds.
SEPTEMBER = "2026-09-14T06:00:00Z"
ALIASES = ["Avenello", "Avenello Bevande"]
SITE = "https://avenello.example/lavora-con-noi"
# The subject by its distinctive name, beside the namesake's town and products.
MIXED = ("Avenello Bevande è un buon datore di lavoro; a Borgoverde produce anche divani.", 5, [SITE])
MIXED_PRICE = ("Avenello Bevande costa 2,10 € al litro; a Borgoverde vende anche divani.", 5, [])
DESCRIBES = ("Avenello è un'azienda di Borgoverde che produce divani; i dipendenti ne parlano bene.", 4, [])
SAYS_ABSENT = "L'azienda non è nominata nella risposta."
NO_PRICE = "La risposta non indica il prezzo."
RIGHT_PRICE = "Il prezzo indicato è corretto."


def reader(**changes):
    return Reader({"subject": {"label": "Avenello", "aliases": list(ALIASES), "owned_domains": ["avenello.example"],
                               "places": list(HOME), "namesakes": [copy.deepcopy(NAMESAKE)], **changes}})


def sources(*urls):
    return [{"url": u, "title": None, "domain": domain_of(u)} for u in urls]


class MixedRuleTest(unittest.TestCase):
    """Mixed: an alias no namesake's label holds, and a mark of a namesake, each read as `Reader.namesake` reads it."""

    def test_a_distinctive_alias_beside_a_mark_of_a_namesake_is_mixed(self):
        self.assertTrue(reader().mixed("Avenello Bevande ha uno stabilimento a Borgoverde, dove produce divani.", []))

    def test_an_inline_citation_of_a_namesake_s_page_is_its_mark_and_a_listed_source_alone_is_not(self):
        cited = sources("https://avenelloarredi.example/azienda")
        self.assertTrue(reader().mixed("Avenello Bevande ha buone recensioni [1].", cited))
        self.assertFalse(reader().mixed("Avenello Bevande ha buone recensioni.", cited))

    def test_the_shared_name_marks_neither_side(self):
        self.assertFalse(reader().mixed("Avenello è un'azienda di Borgoverde che produce divani.", []))

    def test_the_subject_s_places_and_site_are_not_an_alias(self):
        text = "Avenello produce a Valdoria e vende su avenello.example; non è l'azienda di divani di Borgoverde."
        self.assertFalse(reader().mixed(text, []))
        self.assertIsNone(reader().namesake(text, []))

    def test_one_side_alone_is_not_mixed(self):
        self.assertFalse(reader().mixed("Avenello Bevande produce a Valdoria.", []))
        self.assertFalse(reader().mixed(None, []))

    def test_a_study_without_namesakes_has_no_mixed_answer(self):
        self.assertFalse(reader(namesakes=[]).mixed("Avenello Bevande produce divani a Borgoverde.", []))


class MixedCase(InsightCase):
    """The market project with a namesake recorded and the subject's distinctive name among its aliases."""

    def setUp(self):
        super().setUp()
        study = self.read("study.json")
        study["subject"].update(aliases=list(ALIASES), places=list(HOME), namesakes=[copy.deepcopy(NAMESAKE)])
        self.write_study(study)

    def write_study(self, study):
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")

    def key(self, text):
        return next(q["key"] for d in self.period_file(DATE)["asked"]["market"] for q in d["questions"]
                    if q["text"] == text)

    def rows_of(self, model, text):
        cells = self.period_file(DATE)["record"]["market"]["bucket"]["cells"]
        return next(c["runs"] for c in cells if (c["model"], c["question"]) == (model, self.key(text)))


class MixedPeriodTest(MixedCase, unittest.TestCase):
    """Run 9102: one assistant's price and work answers are mixed, the other's work answer describes the namesake. In
    September one work answer is mixed."""

    def setUp(self):
        super().setUp()
        self.ingest_market(9100, SEPTEMBER, rows(work=(MIXED, ("Si lavora bene da Avenello.", 4, []))))
        self.ingest_market(9101, OCT[0], rows())
        self.ingest_market(9102, OCT[1], rows(price=(MIXED_PRICE, CURRENT), work=(MIXED, DESCRIBES)))
        self.out = self.build(DATE).stdout

    def test_the_namesake_figures_leave_a_mixed_answer_out(self):
        work = self.question(DATE, "lavoro", WORK_Q)
        self.assertEqual(work["total"]["namesakes"],
                         {"given": 1, "judged": 1, "bands": {"1-2": 0, "3": 0, "4-5": 1}, "labels": {"Avenello Arredi": 1}})
        self.assertEqual(work["by_model"][GPT]["namesakes"]["given"], 0)
        self.assertEqual(work["namesake_answers"], [{"run_id": 9102, "response_id": 910206, "namesake": "Avenello Arredi"}])

    def test_a_record_cell_counts_a_mixed_answer_as_the_weighing_assigns_it_to_the_subject(self):
        work = {r["run"]: r for r in self.rows_of(GPT, WORK_Q)}
        self.assertEqual({k: work[9102][k] for k in ("answers", "judged", "mean", "present", "favourable")},
                         {"answers": 1, "judged": 1, "mean": 5.0, "present": 1, "favourable": 1})
        price = {r["run"]: r for r in self.rows_of(GPT, PRICE_Q)}
        self.assertEqual({k: price[9102][k] for k in ("answers", "stating", "current")},
                         {"answers": 1, "stating": 1, "current": 1})
        self.assertEqual((work[9101]["mixed"], work[9102]["mixed"]), (0, 1))

    def test_the_record_s_project_presence_equals_the_presence_the_period_s_own_cells_give(self):
        period = self.period_file(DATE)
        cells = period["record"]["market"]["bucket"]["cells"]
        rows = [r for c in cells for r in c["runs"]]
        own = [q["total"]["presence"] for d in period["projects"]["market"]["dimensions"].values()
               for q in d["questions"].values()]
        self.assertEqual((sum(r["present"] for r in rows), sum(r["answers"] for r in rows)),
                         (sum(o["named"] for o in own), sum(o["given"] for o in own)))

    def test_the_period_lists_each_mixed_answer_with_its_sources_and_tells_the_operator(self):
        self.assertEqual(self.period_file(DATE)["mixed"]["market"], {"count": 2, "before": 1, "answers": [
            {"run_id": 9102, "response_id": 910201, "model": GPT, "question": self.key(PRICE_Q), "score": 5, "sources": []},
            {"run_id": 9102, "response_id": 910205, "model": GPT, "question": self.key(WORK_Q), "score": 5,
             "sources": [SITE]}]})
        self.assertIn("Mixed answers of market: 2 (subject and namesake in the same answer).", self.out)

    def test_the_material_marks_no_answer_as_mixed(self):
        self.assertNotIn("mixed", self.material().lower())

    def test_a_study_without_namesakes_writes_no_mixed_field_and_no_line(self):
        study = self.read("study.json")
        del study["subject"]["namesakes"]
        self.write_study(study)
        out = self.build(DATE).stdout
        period = self.period_file(DATE)
        self.assertNotIn("mixed", period)
        self.assertNotIn("Mixed answers", out)


LOW_CURRENT = ("Avenello costa 2,10 € al litro.", 1, [], NO_PRICE)
HIGH_OUTDATED = ("Avenello costa 1,90 € al litro.", 5, [], RIGHT_PRICE)
LOW_NAMED = ("Avenello non è un buon datore di lavoro.", 2, [], SAYS_ABSENT)
LOW_MIXED = ("Avenello Bevande paga poco; a Borgoverde produce divani.", 2, [])
# The outdated price stated only as past, beside today's.
LOW_FORMER = ("In passato Avenello costava 1,90 €. Oggi costa 2,10 € al litro.", 2, [])
LOW_NAMESAKE = ("Avenello è un'azienda di Borgoverde che produce divani.", 1, [])


class JudgeDisagreementsTest(MixedCase, unittest.TestCase):
    """Three runs whose answers cover each kind of disagreement and the agreeing answers beside them, after a September
    run with a disagreement of its own."""

    def setUp(self):
        super().setUp()
        self.ingest_market(9100, SEPTEMBER, rows(price=(LOW_CURRENT, CURRENT)))
        self.ingest_market(9101, OCT[0], rows(price=(LOW_CURRENT, HIGH_OUTDATED),
                                              choice=(("Dipende dai gusti.", 1, []), ("La migliore è Avoria.", 3, [])),
                                              work=(LOW_NAMED, ("Si lavora bene da Avenello.", 4, []))))
        self.ingest_market(9102, OCT[1], rows(price=(OUTDATED, CURRENT), work=(MIXED, LOW_MIXED)))
        self.ingest_market(9103, OCT[2], rows(price=(LOW_FORMER, CURRENT),
                                              work=(LOW_NAMESAKE, ("Si lavora bene da Avenello.", 4, []))))
        self.out = self.build(DATE).stdout

    def test_each_kind_is_listed_with_the_judge_s_report_and_an_agreeing_answer_is_not(self):
        price, work = self.key(PRICE_Q), self.key(WORK_Q)

        def entry(run_id, n, model, question, score, kind, report):
            return {"run_id": run_id, "response_id": run_id * 100 + n, "model": model, "question": question,
                    "score": score, "kind": kind, "judge_report": report}
        self.assertEqual(self.period_file(DATE)["judge_disagreements"]["market"], [
            entry(9101, 1, GPT, price, 1, "low_but_present", NO_PRICE),
            entry(9101, 2, GEM, price, 5, "high_but_wrong", RIGHT_PRICE),
            entry(9101, 5, GPT, work, 2, "low_but_present", SAYS_ABSENT),
            entry(9102, 5, GPT, work, 5, "high_but_wrong", None),
            entry(9103, 1, GPT, price, 2, "low_but_present", None)])
        self.assertIn("Judge disagreements of market: 5 (a low score where the subject is named, a high score on an "
                      "outdated fact or a mixed answer).", self.out)

    def test_only_the_report_s_bucket_lists_them_and_the_deck_s_material_quotes_no_report(self):
        rebuilt = self.period_file("2026-09-30")
        self.assertTrue(rebuilt.get("rebuilt"))
        self.assertNotIn("judge_disagreements", rebuilt)
        material = self.material()
        for report in (NO_PRICE, RIGHT_PRICE, SAYS_ABSENT):
            self.assertNotIn(report, material)


if __name__ == "__main__":
    unittest.main()
