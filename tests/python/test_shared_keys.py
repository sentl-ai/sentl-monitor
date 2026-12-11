"""Two projects of a study may share a dimension key: each project's record holds its own headlines, and the material
states each under its project (ARCHITECTURE.md §The record)."""

import json
import unittest
from unittest import mock

import fixtures
from fixtures import GEM, GPT, WORK_Q, market_project, project, results, run
from test_detect import ADOPTED
from test_first_period import REPORT, FirstPeriodCase, rows_of, series_day

BRAND, MARKET = "Avenello · Con il marchio", "Avenello · Mercato"
PACK = "La confezione di Avenello è riciclabile?"


def pack(scores, run_id):
    return [{"id": run_id * 1000 + n, "model_id": m, "question": PACK, "dimension": "Confezione", "sentiment": "neutral",
             "answer": f"La confezione di Avenello è riciclabile, secondo il produttore ({score}).",
             "judge_score": score, "sources": []} for n, (m, score) in enumerate(zip((GPT, GEM), scores))]


class SharedKeyTest(FirstPeriodCase, unittest.TestCase):
    """The branded project's Confezione is archived when it is adopted, so it gets no theme, and the
    market project, adopted next with its employer dimension named Confezione, takes the key
    `confezione`; Confezione is then restored in the branded project. Both projects measure a
    dimension keyed `confezione`, with a question keyed `confezione-1`. The branded one moves from
    1.25 in October to 4.75 in November."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.dict(fixtures.QUESTION_DIM, {WORK_Q: "Confezione"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.adopt(at=ADOPTED)
        market = market_project()
        market["project"]["dimensions"][2]["name"] = "Confezione"
        self.cli("adopt", "--study", self.study, "--project", self.save("market.json", market),
                 "--run", self.save("market-run.json", results(9000, "2026-09-29T06:00:00Z", rows_of(1))),
                 "--key", "market", check=0, at=ADOPTED)
        restored = project()
        restored["project"]["dimensions"][2]["archived"] = False
        self.detect(restored, "2026-10-02T12:00:00Z")
        self.answer_operator()
        study = self.read("study.json")
        for theme in study["themes"]:
            theme["origins"] = [{"kind": "client_issue", "detail": "Domande al servizio clienti, 2026"}]
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False), encoding="utf-8")
        for n, (d, scores) in enumerate(((1, (1, 2)), (8, (1, 1)), (15, (5, 4)), (24, (5, 5)))):
            self.ingest(run(run_id=9301 + n, started=series_day(d), extra=pack(scores, 9301 + n)), name=f"b-{n}.json")
        for n in range(1, 25):
            self.ingest_market(9100 + n, series_day(n), rows_of(n))
        self.build(REPORT)

    def test_the_two_projects_share_the_key(self):
        keys = {p["key"]: [d["key"] for d in p["dimensions"] if not d["archived"]]
                for p in self.read("study.json")["projects"]}
        self.assertEqual(keys, {"brand": ["salute", "prezzo", "confezione"],
                                "market": ["prezzo-2", "scelta", "confezione"]})

    def test_both_projects_dimension_of_the_shared_key_is_compared(self):
        record = self.period_file(REPORT)["record"]
        self.assertEqual(sorted(record), ["brand", "market"])
        self.assertEqual(sorted(record["brand"]["headlines"]["dimensions"]), ["confezione", "prezzo", "salute"])
        self.assertEqual(sorted(record["market"]["headlines"]["dimensions"]), ["confezione", "prezzo-2", "scelta"])
        brand = record["brand"]["headlines"]["dimensions"]["confezione"]["mean"]
        self.assertEqual((brand["before"], brand["now"], brand["provisional"]), (1.25, 4.75, True))
        market = record["market"]["headlines"]["dimensions"]["confezione"]["mean"]
        self.assertEqual((market["before"], market["now"], market["label"]), (3.0, 3.5, "changed"))

    def test_the_material_states_each_project_s_dimension_under_its_project(self):
        material = (self.study / f"history/material/{REPORT}.md").read_text(encoding="utf-8")
        changes = material[material.index("## Changes since the bucket before"):]
        sections = {s.split(":", 1)[0]: s.split("\n## ")[0] for s in changes.split("### Project ")[1:]}
        brand, market = sections[BRAND], sections[MARKET]
        self.assertIn("- dimension Confezione mean rating: 1,25 before, 4,75 now, difference +3,50, on 2 and 2 runs: "
                      "provisional", brand)
        self.assertIn(f"«{PACK}»", brand)
        self.assertNotIn(f"«{PACK}»", market)
        self.assertIn("- dimension Confezione mean rating: 3,00 before, 3,50 now", market)
        self.assertIn(f"«{WORK_Q}»", market)


if __name__ == "__main__":
    unittest.main()
