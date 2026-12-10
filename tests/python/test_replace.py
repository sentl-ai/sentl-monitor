"""A project replaced by another (DEVPLAN M42). `replace` records the operator's choice; with `exclude` the replaced
project leaves the periods dated from the replacement on, and with `continue` its runs are read as the successor's: a
question with the same text is one question, a topic with the same name one topic. The skill never takes the choice:
`adopt` says when a project looks like a replacement, and `period` stops until the choice is recorded."""

import contextlib
import json
import os
import time
import unittest

from fixtures import (CHOICE_Q, GEM, GPT, NEW, PRICE_Q, WORK_Q, StudyCase, listing, market_project, project, results,
                      weekly)
from sentlmon import common, deck, i18n, pack, quick
from test_insights_period import rows

OCT = weekly("2026-10-05", 4)
DATE = "2026-10-31"
CHANGE = "2026-10-19"
# The successor asks the market project's price question as it was, its choice question with other spacing and case,
# a question of its own on taste, and no longer the question on work.
TASTE_Q = "Che sapore ha la bevanda all'avena Avenello?"
CHOICE_RESPACED = "qual è la migliore bevanda  all'avena da comprare?"
SUCCESSOR_DIMS = [(41, "Prezzo", [(901, PRICE_Q)]), (42, "Scelta", [(902, CHOICE_RESPACED)]),
                  (43, "Gusto", [(903, TASTE_Q)])]
DIMENSION = {PRICE_Q: "Prezzo", CHOICE_Q: "Scelta", CHOICE_RESPACED: "Scelta", WORK_Q: "Lavoro", TASTE_Q: "Gusto"}
ANSWER = {PRICE_Q: "Avenello costa 2,10 € al litro.", CHOICE_RESPACED: "La migliore è Avoria.",
          TASTE_Q: "Avenello ha un gusto delicato di avena."}
BEFORE, AFTER = ["Acme Chat", "Orbit Reason"], ["Orbit Reason", "Zenith Answer"]


@contextlib.contextmanager
def zone(spec):
    """The process's local time zone set to the POSIX zone `spec` ("XST-13" is 13 hours ahead of UTC)."""
    old = os.environ.get("TZ")
    os.environ["TZ"] = spec
    time.tzset()
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old
        time.tzset()


def successor_project(project_id=602, name="Avenello · Mercato 2026", dims=SUCCESSOR_DIMS, models=(NEW, GEM)):
    rubric = {"1": "a", "2": "b", "3": "c", "4": "d", "5": "e"}
    return {"project": {
        "id": project_id, "name": name, "organization": "example-org", "schedule_frequency": "weekly", "rounds": 1,
        "is_active": True, "researcher_model_ids": list(models),
        "dimensions": [{"id": did, "name": dname, "archived": False,
                        "questions": [{"id": qid, "label": text[:40], "question": text, "grading_rubric": rubric,
                                       "additional_instructions": ""} for qid, text in questions]}
                       for did, dname, questions in dims]}}


def successor_results(run_id, started, project_id=602, texts=(PRICE_Q, CHOICE_RESPACED, TASTE_Q), models=(NEW, GEM)):
    """Every question of the successor answered by its two assistants, rated 4."""
    responses = [{"id": run_id * 100 + n, "model_id": model, "question": text, "dimension": DIMENSION[text],
                  "answer": ANSWER[text], "judge_score": 4, "sentiment": "positive",
                  "sources": [{"url": "https://guida.example/avena", "title": "avena"}]}
                 for n, (text, model) in enumerate(((t, m) for t in texts for m in models), 1)]
    return {"run": {"id": run_id, "project_id": project_id, "organization": "example-org", "status": "completed",
                    "trigger": "scheduled", "reputation_score": None, "error": None, "started_at": started,
                    "finished_at": started, "responses": responses}}


class ReplaceCase(StudyCase):
    """The market project ran on 5 and 12 October with Acme Chat and Orbit Reason; its successor, adopted next to it,
    ran on 19 and 26 October with Orbit Reason and Zenith Answer (`MODELS`)."""

    MODELS = (NEW, GEM)

    def setUp(self):
        super().setUp()
        self.adopt_market(rows())
        for n in range(2):
            self.ingest_market(9101 + n, OCT[n], rows())
        self.adopted = self.adopt_successor()
        for n in range(2):
            self.ingest_successor(9301 + n, OCT[2 + n])

    def adopt_successor(self, key="successor", data=None, check=0):
        proc = self.cli("adopt", "--study", self.study, "--project",
                        self.save(f"{key}.json", data or successor_project(models=self.MODELS)),
                        "--run", self.save(f"{key}-run.json",
                                           successor_results(9300, "2026-10-18T06:00:00Z", models=self.MODELS)),
                        "--key", key, check=check, at="2026-10-18T00:00:00Z")
        study = self.read("study.json")
        for theme in study["themes"]:
            theme["origins"] = theme.get("origins") or [{"kind": "client_issue", "detail": "Domande al servizio clienti, 2026"}]
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        return proc

    def ingest_successor(self, run_id, started):
        self.cli("ingest", "--study", self.study, "--project", "successor",
                 "--results", self.save(f"s-{run_id}.json", successor_results(run_id, started, models=self.MODELS)),
                 check=0)

    def replace(self, series, *extra, check=0, at=None):
        return self.cli("replace", "--study", self.study, "--project", "market", "--by", "successor",
                        *(["--series", series] if series else []), *extra, check=check, at=at)

    def model(self):
        folder, _, study, period, _ = deck.load(self.study, DATE)
        return deck.build_model(folder, study, period, {})

    def rendered(self):
        self.cli("deck", "--study", self.study, "--date", DATE, check=0)
        return deck.page_of(self.study, DATE)[0]

    def placed(self, m):
        return [q["text"] for b in deck.present(m) for q in m["blocks"][b]["placed"]]


class ReplaceCommandTest(ReplaceCase, unittest.TestCase):

    def test_the_choice_and_its_date_are_recorded_and_the_replaced_project_is_kept(self):
        proc = self.replace("exclude", "--date", CHANGE)
        study = self.read("study.json")
        self.assertEqual([p["key"] for p in study["projects"]], ["market", "successor"])
        market = study["projects"][0]
        self.assertEqual({k: market["replaced"][k] for k in ("by", "date", "series")},
                         {"by": "successor", "date": CHANGE, "series": "exclude"})
        self.assertNotIn("replaced", study["projects"][1])
        self.assertEqual(self.read("sentl.json")["projects"]["market"]["replaced"],
                         {"by": "successor", "date": CHANGE, "series": "exclude"})
        self.assertTrue((self.study / "history/versions/market-001.json").is_file())
        self.assertTrue((self.study / "history/runs/market/9101.json.gz").is_file())
        self.assertIn("exclude", proc.stdout)
        self.assertIn(CHANGE, proc.stdout)

    def test_series_has_no_default_and_the_command_refuses_without_it(self):
        proc = self.replace(None, "--date", CHANGE, check=2)
        self.assertIn("--series", proc.stderr)
        self.assertNotIn("replaced", self.read("study.json")["projects"][0])

    def test_series_takes_one_of_the_three_answers_only(self):
        self.replace("keep", check=2)
        self.assertNotIn("replaced", self.read("study.json")["projects"][0])

    def test_a_second_call_changes_the_choice_and_says_so(self):
        self.replace("exclude", "--date", CHANGE)
        proc = self.replace("continue", "--date", CHANGE)
        self.assertIn("changed from exclude to continue", proc.stdout)
        self.assertEqual(self.read("study.json")["projects"][0]["replaced"]["series"], "continue")
        self.assertEqual(self.read("sentl.json")["projects"]["market"]["replaced"]["series"], "continue")

    def test_the_date_is_today_when_not_given(self):
        self.replace("exclude", at="2026-10-20T09:00:00Z")
        self.assertEqual(self.read("study.json")["projects"][0]["replaced"]["date"], "2026-10-20")

    @unittest.skipUnless(hasattr(time, "tzset"), "the local time zone is set with time.tzset")
    def test_the_date_not_given_is_the_local_day_as_for_period(self):
        with zone("XST-13"):
            self.replace("exclude", at="2026-10-19T20:00:00Z")
        self.assertEqual(self.read("study.json")["projects"][0]["replaced"]["date"], "2026-10-20")

    def test_a_date_is_written_yyyy_mm_dd_only(self):
        # Python 3.11 and later read the first two as 19 October 2026: stored as typed, they compared as strings with
        # the period's date and left nothing out.
        for written in ("20261019", "2026-W43-1", "2026-10-19T00:00", "2026-1-9"):
            proc = self.replace("exclude", "--date", written, check=2)
            self.assertIn("YYYY-MM-DD", proc.stdout + proc.stderr)
        self.assertNotIn("replaced", self.read("study.json")["projects"][0])

    def test_a_second_series_is_not_carried_on_into_the_same_successor(self):
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, OCT[0], rows())
        self.replace("continue", "--date", CHANGE)
        proc = self.cli("replace", "--study", self.study, "--project", "trade", "--by", "successor", "--series",
                        "continue", "--date", CHANGE, check=2)
        self.assertIn("market already carries its series on into successor", proc.stdout + proc.stderr)
        self.assertNotIn("replaced", next(p for p in self.read("study.json")["projects"] if p["key"] == "trade"))
        self.cli("replace", "--study", self.study, "--project", "trade", "--by", "successor", "--series", "exclude",
                 "--date", CHANGE, check=0)

    def test_several_projects_may_leave_the_study_for_one_successor(self):
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, OCT[0], rows())
        self.replace("exclude", "--date", CHANGE)
        self.cli("replace", "--study", self.study, "--project", "trade", "--by", "successor", "--series", "exclude",
                 "--date", CHANGE, check=0)

    def test_a_project_not_set_up_in_sentl_is_refused_with_the_reason(self):
        for key in ("market", "successor"):
            binding = self.read("sentl.json")
            saved = binding["projects"].pop(key)
            (self.study / "sentl.json").write_text(json.dumps(binding), encoding="utf-8")
            proc = self.replace("exclude", "--date", CHANGE, check=2)
            self.assertIn(f"{key} is in study.json but not in sentl.json", proc.stdout + proc.stderr)
            binding["projects"][key] = saved
            (self.study / "sentl.json").write_text(json.dumps(binding), encoding="utf-8")
        self.assertNotIn("replaced", self.read("study.json")["projects"][0])

    def test_a_project_cannot_replace_itself_or_one_the_study_lacks(self):
        self.cli("replace", "--study", self.study, "--project", "market", "--by", "market", "--series", "exclude", check=2)
        self.cli("replace", "--study", self.study, "--project", "market", "--by", "absent", "--series", "exclude", check=2)
        self.cli("replace", "--study", self.study, "--project", "market", "--by", "successor", "--series", "exclude",
                 "--date", "19/10/2026", check=2)
        self.assertNotIn("replaced", self.read("study.json")["projects"][0])


class AdoptHintTest(ReplaceCase, unittest.TestCase):

    def test_adopting_a_project_asking_mostly_the_same_questions_says_it_looks_like_a_replacement(self):
        out = self.adopted.stdout
        self.assertIn("successor looks like a replacement of market: 2 of its 3 questions are worded as market's", out)
        self.assertIn("exclude", out)
        self.assertIn("continue", out)
        self.assertIn("  apart: successor does not replace market", out)
        self.assertIn("--series exclude|continue|apart", out)

    def test_a_project_with_other_questions_is_not_called_a_replacement(self):
        proc = self.cli("adopt", "--study", self.study, "--project", self.save("brand.json", project()), "--key", "brand",
                        check=0)
        self.assertNotIn("replacement", proc.stdout)


class UnrecordedChoiceTest(ReplaceCase, unittest.TestCase):

    def test_period_stops_until_the_operator_chooses(self):
        proc = self.build(DATE, check=2)
        said = proc.stdout + proc.stderr
        self.assertIn("successor looks like a replacement of market", said)
        self.assertIn("--series exclude", said)
        self.assertIn("continue", said)
        self.assertFalse((self.study / f"history/periods/{DATE}.json").exists())

    def test_projects_whose_runs_overlap_run_side_by_side_and_need_no_choice(self):
        self.ingest_market(9103, OCT[3], rows())
        self.build(DATE)
        self.assertEqual(sorted(self.period_file(DATE)["projects"]), ["market", "successor"])

    def test_the_operator_is_offered_three_answers(self):
        said = self.build(DATE, check=2).stdout + self.build(DATE, check=2).stderr
        for line in ("  exclude: market leaves", "  continue: successor carries on", "  apart: successor does not replace"):
            self.assertIn(line, said)
        self.assertIn("--series exclude|continue|apart", said)

    def test_a_successor_run_started_by_hand_before_the_last_run_of_the_old_project_hides_no_replacement(self):
        # Started when the successor was created, on 10 October; the market project ran on 12 October for the last time.
        self.ingest_successor(9300, "2026-10-10T06:00:00Z")
        said = self.build(DATE, check=2).stderr
        self.assertIn("successor looks like a replacement of market", said)
        self.assertIn("market has not run since 2026-10-12 while successor ran on 2 days after it", said)


class SeparateSeriesTest(ReplaceCase, unittest.TestCase):
    """The operator answers that the successor replaces nothing: the two projects are separate series."""

    def test_the_answer_is_recorded_and_period_stops_asking(self):
        proc = self.replace("apart")
        self.assertIn("successor does not replace market: both are separate series", proc.stdout)
        study = self.read("study.json")
        self.assertEqual(study["projects"][0]["apart"], ["successor"])
        self.assertNotIn("replaced", study["projects"][0])
        self.build(DATE)
        self.assertEqual(sorted(self.period_file(DATE)["projects"]), ["market", "successor"])

    def test_a_later_answer_replaces_the_earlier_one_and_says_so(self):
        self.replace("continue", "--date", CHANGE)
        proc = self.replace("apart")
        self.assertIn("The choice changed from continue to apart", proc.stdout)
        market = self.read("study.json")["projects"][0]
        self.assertNotIn("replaced", market)
        self.assertNotIn("replaced", self.read("sentl.json")["projects"]["market"])
        proc = self.replace("exclude", "--date", CHANGE)
        self.assertIn("The choice changed from apart to exclude", proc.stdout)
        self.assertNotIn("apart", self.read("study.json")["projects"][0])


class SideBySideTest(StudyCase, unittest.TestCase):
    """A project for another audience asks the market project's questions."""

    def setUp(self):
        super().setUp()
        self.adopt_market(rows())
        self.ingest_market(9101, OCT[0], rows())
        self.ingest_market(9102, OCT[1], rows())

    def trade(self, run_id, started):
        self.cli("ingest", "--study", self.study, "--project", "trade",
                 "--results", self.save(f"trade-{run_id}.json", results(run_id, started, rows(), 603)), check=0)

    def test_a_first_run_after_the_others_latest_does_not_stop_the_period(self):
        # Its first run, on 14 October, follows the market project's latest ingested run, of 12 October.
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, "2026-10-14T06:00:00Z", rows())
        self.build("2026-10-15")
        self.assertEqual(sorted(self.period_file("2026-10-15")["projects"]), ["market", "trade"])

    def test_a_project_paused_in_sentl_while_the_other_goes_on_stops_the_period(self):
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, OCT[2], rows())
        self.build(DATE)
        paused = market_project()
        paused["project"]["is_active"] = False
        self.save("project-601.json", paused)
        said = self.build(DATE, check=2).stderr
        self.assertIn("trade looks like a replacement of market", said)
        self.assertIn("market is paused in Sentl (inbox/project-601.json)", said)

    def test_projects_that_ran_side_by_side_in_an_earlier_period_never_stop_one(self):
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, OCT[0], rows())
        self.trade(9202, OCT[1])
        self.publish("2026-10-15")
        for n, started in enumerate(weekly("2026-10-19", 3)):
            self.trade(9203 + n, started)
        archived = market_project()
        archived["project"]["archived"] = True
        self.save("project-601.json", archived)
        self.build("2026-11-15")
        self.assertEqual(list(self.period_file("2026-11-15")["projects"]), ["trade"])

    def test_a_period_built_before_a_handover_showed_does_not_make_the_projects_side_by_side(self):
        # Built on 15 October, with trade's one run of 13 October, the day after the market project's last: that period
        # holds both, yet they never ran side by side.
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, "2026-10-13T06:00:00Z", rows())
        self.build("2026-10-15")
        self.assertEqual(sorted(self.period_file("2026-10-15")["projects"]), ["market", "trade"])
        self.trade(9202, OCT[2])
        self.trade(9203, OCT[3])
        self.assertIn("trade looks like a replacement of market", self.build(DATE, check=2).stderr)

    def test_without_that_period_the_same_runs_stop_the_period(self):
        self.adopt_audience("trade", 603, "Avenello · Chi lavora nel settore", 9201, OCT[0], rows())
        self.trade(9202, OCT[1])
        for n, started in enumerate(weekly("2026-10-19", 3)):
            self.trade(9203 + n, started)
        self.build("2026-11-15", check=2)


class ExcludeTest(ReplaceCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.replace("exclude", "--date", CHANGE)

    def test_the_period_leaves_the_replaced_project_out(self):
        out = self.build(DATE).stdout
        period = self.period_file(DATE)
        self.assertEqual(period["runs"], {"successor": [9301, 9302]})
        self.assertEqual(list(period["projects"]), ["successor"])
        self.assertIn("market is left out of the period: successor replaced it on 2026-10-19", out)

    def test_a_period_dated_before_the_replacement_keeps_the_replaced_project(self):
        self.build("2026-10-15")
        self.assertEqual(self.period_file("2026-10-15")["runs"], {"market": [9101, 9102]})

    def test_the_deck_counts_only_the_successors_questions(self):
        self.build(DATE)
        m = self.model()
        self.assertEqual(m["totals"]["questions"], 3)
        self.assertEqual(sorted(self.placed(m)), sorted([PRICE_Q, CHOICE_RESPACED, TASTE_Q]))
        self.assertEqual([r["name"] for r in m["method"]], ["Mercato 2026"])
        page = self.rendered()
        self.assertIn("Abbiamo fatto 3 domande", page)
        self.assertIn("Le 3 domande", page)
        self.assertNotIn(deck.esc(WORK_Q), page)

    def test_pending_reads_no_listing_of_the_replaced_project(self):
        self.save("runs-602.json", listing([(9301, "completed", OCT[2]), (9302, "completed", OCT[3])], project_id=602))
        out = self.cli("pending", "--study", self.study, "--date", DATE, check=0).stdout
        self.assertIn("2 already ingested", out)

    def test_runs_says_the_replaced_project_is_read_no_more(self):
        out = self.cli("runs", "--study", self.study, "--project", "market", "--date", "2026-11-30", check=0).stdout
        self.assertIn("market was replaced by successor on 2026-10-19", out)
        self.assertIn("Fetch: none", out)

    def test_the_pack_leaves_out_the_runs_of_the_replaced_project_after_the_latest_report(self):
        self.ingest_market(9103, "2026-10-27T06:00:00Z", rows())
        self.publish(DATE)
        held = pack.select(pack.Study(self.study))
        self.assertIn("history/runs/successor/9302.json.gz", held)
        self.assertNotIn("history/runs/market/9103.json.gz", held)
        self.assertIn("history/versions/market-001.json", held)


class ContinueTest(ReplaceCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.replace("continue", "--date", CHANGE)
        self.out = self.build(DATE).stdout

    def test_the_replaced_projects_runs_are_read_as_the_successors(self):
        period = self.period_file(DATE)
        self.assertEqual(period["runs"], {"market": [9101, 9102], "successor": [9301, 9302]})
        self.assertEqual(list(period["projects"]), ["successor"])
        self.assertEqual([d["name"] for d in period["asked"]["successor"]], ["Prezzo", "Scelta", "Gusto", "Lavoro"])
        block = period["projects"]["successor"]
        self.assertEqual(sorted(block["by_model"]), sorted([GPT, GEM, NEW]))
        self.assertIn("The runs of market are read as successor's", self.out)
        [continued] = period["continued"]
        self.assertEqual((continued["project"], continued["by"], continued["date"]), ("market", "successor", CHANGE))

    def test_the_halves_compare_the_successor_with_the_replaced_project(self):
        comparison = self.period_file(DATE)["comparison"]
        self.assertEqual({d: e["status"] for d, e in comparison["dimensions"]["successor"].items()},
                         {"prezzo-2": "compared", "scelta-2": "compared", "gusto": "new"})
        self.assertIn({"project": "successor", "change": "dimension_archived", "dimension": "lavoro", "name": "Lavoro"},
                      comparison["design_changes"])

    def test_a_question_asked_by_both_is_one_question_with_their_answers_pooled(self):
        block = self.period_file(DATE)["projects"]["successor"]
        price = block["dimensions"]["prezzo-2"]["questions"]["prezzo-2-1"]["total"]
        choice = block["dimensions"]["scelta-2"]["questions"]["scelta-2-1"]["total"]
        self.assertEqual((price["received"], choice["received"]), (8, 8))

    def test_one_row_per_question_and_per_topic(self):
        m = self.model()
        for key in deck.present(m):
            for kind in ("rows", "questions"):
                labels = [r["label"] for r in m["blocks"][key][kind]]
                self.assertEqual(len(labels), len(set(labels)), (key, kind, labels))
        topics = [r["label"] for b in ("reach", "description") for r in m["blocks"][b]["rows"]]
        self.assertEqual(sorted(topics), ["Gusto", "Lavoro", "Prezzo", "Scelta"])

    def test_questions_one_project_asks_stay_rows_of_their_own(self):
        m = self.model()
        judged = {r["label"]: r["judged"] for r in m["blocks"]["description"]["questions"]}
        self.assertEqual(judged[PRICE_Q], 8)
        self.assertEqual(judged[WORK_Q], 4)
        self.assertEqual(judged[TASTE_Q], 4)

    def test_a_question_only_the_replaced_project_asked_keeps_its_fields(self):
        study = self.read("study.json")
        work = next(q for p in study["projects"] if p["key"] == "market" for d in p["dimensions"]
                    for q in d["questions"] if q["text"] == WORK_Q)
        [dims] = [dims for p, dims in common.measured(study, self.period_file(DATE)) if p["key"] == "successor"]
        [found] = [q for d in dims for q in d["questions"] if q["text"] == WORK_Q]
        self.assertEqual(found["rubric"], work["rubric"])

    def test_the_facts_of_the_old_projects_matched_question_are_kept(self):
        # Only the market project's price question records a fact.
        [dims] = [dims for p, dims in common.measured(self.read("study.json"), self.period_file(DATE))
                  if p["key"] == "successor"]
        [price] = [q for d in dims for q in d["questions"] if q["text"] == PRICE_Q]
        self.assertEqual([f["fact"] for f in price["facts"]], ["Il prezzo al litro è 2,10 € dal 2026"])
        scope = self.period_file(DATE)["projects"]["successor"]["dimensions"]["prezzo-2"]["questions"]["prezzo-2-1"]
        self.assertEqual(scope["facts"]["total"]["given"], 8)
        self.assertEqual([r["label"] for r in self.model()["blocks"]["facts"]["questions"]], [PRICE_Q])

    def test_the_successors_record_of_the_same_fact_wins_and_another_fact_stands_beside_it(self):
        study = self.read("study.json")
        price = next(p for p in study["projects"] if p["key"] == "successor")["dimensions"][0]["questions"][0]
        price["facts"] = [{"fact": "Il prezzo al litro è 2,10 € dal 2026", "source": "https://avenello.example/listino",
                           "date": "2026-10-20", "current": ["2,10 €"], "outdated": ["1,90 €"]},
                          {"fact": "La confezione è da un litro", "source": "https://avenello.example/listino",
                           "date": "2026-10-20", "current": ["un litro"], "outdated": []}]
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        [dims] = [dims for p, dims in common.measured(study, self.period_file(DATE)) if p["key"] == "successor"]
        [price] = [q for d in dims for q in d["questions"] if q["text"] == PRICE_Q]
        self.assertEqual([(f["fact"], f["source"]) for f in price["facts"]],
                         [("Il prezzo al litro è 2,10 € dal 2026", "https://avenello.example/listino"),
                          ("La confezione è da un litro", "https://avenello.example/listino")])
        market = next(p for p in study["projects"] if p["key"] == "market")["dimensions"][0]["questions"][0]
        market["facts"].append({"fact": "Il prezzo è uguale in tutti i negozi", "source": "https://avenello.example/prezzi",
                                "date": "2026-09-01", "current": ["tutti i negozi"], "outdated": []})
        [dims] = [dims for p, dims in common.measured(study, self.period_file(DATE)) if p["key"] == "successor"]
        [price] = [q for d in dims for q in d["questions"] if q["text"] == PRICE_Q]
        self.assertEqual([f["fact"] for f in price["facts"]],
                         ["Il prezzo è uguale in tutti i negozi", "Il prezzo al litro è 2,10 € dal 2026",
                          "La confezione è da un litro"])

    def test_the_list_of_questions_and_the_cover_count_each_question_once(self):
        m = self.model()
        self.assertEqual(sorted(self.placed(m)), sorted([PRICE_Q, CHOICE_RESPACED, TASTE_Q, WORK_Q]))
        self.assertEqual(m["totals"]["questions"], 4)
        page = self.rendered()
        self.assertIn("Abbiamo fatto 4 domande", page)
        self.assertIn("Le 4 domande", page)
        self.assertEqual(page.count(f'<div class="q-line">{deck.esc(PRICE_Q)}</div>'), 1)

    def test_the_method_slide_names_the_assistants_before_and_after_and_the_date(self):
        m = self.model()
        self.assertEqual(m["changes"], [{"date": CHANGE, "before": BEFORE, "after": AFTER, "pooled": True}])
        self.assertEqual([r["runs"] for r in m["method"]], [4])
        self.assertIn("<p>Dal 19 ottobre 2026 le domande sono poste a Orbit Reason, Zenith Answer; prima erano poste a "
                      "Acme Chat, Orbit Reason. Le risposte di prima e di dopo sono contate insieme.</p>",
                      deck._method({}, m, deck.DECK["it"], "it"))
        self.assertIn("<p>From 19 October 2026 the questions are put to Orbit Reason, Zenith Answer; before, they were put "
                      "to Acme Chat, Orbit Reason. The answers from before and after are counted together.</p>",
                      deck._method({}, m, deck.DECK["en"], "en"))

    def test_the_method_slide_says_nothing_of_a_change_in_a_period_without_one(self):
        self.replace("exclude", "--date", CHANGE)
        self.build(DATE)
        m = self.model()
        self.assertEqual(m["changes"], [])
        self.assertNotIn("Dal 19 ottobre", deck._method({}, m, deck.DECK["it"], "it"))

    def test_the_quick_deck_says_it_too(self):
        m = self.model()
        self.assertIn("Dal 19 ottobre 2026 le domande sono poste a Orbit Reason, Zenith Answer;",
                      quick._method(m, quick.QUICK["it"], "it"))

    def test_a_deck_of_a_period_built_before_the_choice_changed_is_refused(self):
        self.replace("exclude", "--date", CHANGE)
        proc = self.cli("deck", "--study", self.study, "--date", DATE, check=2)
        self.assertIn(f"run period --date {DATE} again", proc.stdout + proc.stderr)


class ChoiceChangedTest(ReplaceCase, unittest.TestCase):
    """October's period is published under one answer and November's built under another: across that break the
    successor is not compared with October."""

    NOV = "2026-11-30"

    def october(self, series):
        self.replace(series, "--date", CHANGE)
        (self.study / "reports").mkdir(exist_ok=True)
        (self.study / "reports" / f"{DATE}.deck.json").write_text(
            json.dumps({"schema": deck.SCHEMA, "date": DATE, "actions": []}), encoding="utf-8")
        self.publish(DATE)

    def november(self, series):
        self.replace(series, "--date", CHANGE)
        for n, started in enumerate(weekly("2026-11-02", 4)):
            self.ingest_successor(9303 + n, started)
        return self.build(self.NOV).stdout

    def statuses(self):
        comparison = self.period_file(self.NOV)["comparison"]
        self.assertEqual(comparison["previous"], DATE)
        return {e["status"] for e in comparison["dimensions"]["successor"].values()}

    def test_a_period_built_under_continue_is_not_compared_once_the_answer_is_exclude(self):
        self.october("continue")
        out = self.november("exclude")
        self.assertEqual(self.statuses(), {"new"})
        self.assertIn(f"successor is not compared with the period of {DATE}: that period was built under another answer "
                      "for market (continue, by successor; now exclude, by successor) (tell the operator).", out)

    def test_a_period_built_under_exclude_is_not_compared_once_the_answer_is_continue(self):
        self.october("exclude")
        out = self.november("continue")
        self.assertEqual(self.statuses(), {"new"})
        self.assertIn("(exclude, by successor; now continue, by successor)", out)
        folder, _, study, period, _ = deck.load(self.study, self.NOV)
        self.assertEqual(deck.build_model(folder, study, period, {})["second"]["rows"], [])

    def test_a_period_built_under_the_same_answer_is_compared(self):
        self.october("exclude")
        out = self.november("exclude")
        self.assertIn("compared", self.statuses())
        self.assertNotIn("is not compared with the period", out)
        folder, _, study, period, _ = deck.load(self.study, self.NOV)
        self.assertTrue(deck.build_model(folder, study, period, {})["second"]["rows"])


class SameAssistantsTest(ReplaceCase, unittest.TestCase):
    """The successor puts its questions to the assistants the market project put them to."""

    MODELS = (GPT, GEM)

    def test_the_method_slide_says_nothing_of_assistants_that_did_not_change(self):
        self.replace("continue", "--date", CHANGE)
        self.build(DATE)
        m = self.model()
        self.assertEqual(m["changes"], [])
        self.assertNotIn("Dal 19 ottobre", deck._method({}, m, deck.DECK["it"], "it"))


class ContinueAcrossIntervalsTest(ReplaceCase, unittest.TestCase):
    """The market project ran in September and its successor in October: the first period's rebuilt September holds
    the market project's runs read as the successor's, so October is compared with it."""

    def setUp(self):
        StudyCase.setUp(self)
        self.adopt_market(rows())
        for n, started in enumerate(weekly("2026-09-07", 3)):
            self.ingest_market(9101 + n, started, rows())
        self.adopt_successor()
        for n in range(2):
            self.ingest_successor(9301 + n, OCT[2 + n])

    def test_the_series_goes_on_across_the_change(self):
        self.replace("continue", "--date", CHANGE)
        self.build(DATE)
        rebuilt = self.period_file("2026-09-30")
        self.assertEqual(rebuilt["runs"], {"market": [9101, 9102, 9103]})
        self.assertEqual(list(rebuilt["projects"]), ["successor"])
        comparison = self.period_file(DATE)["comparison"]
        self.assertEqual(comparison["previous"], "2026-09-30")
        self.assertEqual({d: e["status"] for d, e in comparison["dimensions"]["successor"].items()},
                         {"prezzo-2": "compared", "scelta-2": "compared", "gusto": "new"})

    def test_a_period_without_the_old_projects_runs_keeps_its_facts(self):
        self.replace("continue", "--date", CHANGE)
        out = self.build(DATE).stdout
        [dims] = [dims for p, dims in common.measured(self.read("study.json"), self.period_file(DATE))
                  if p["key"] == "successor"]
        [price] = [q for d in dims for q in d["questions"] if q["text"] == PRICE_Q]
        self.assertEqual([f["fact"] for f in price["facts"]], ["Il prezzo al litro è 2,10 € dal 2026"])
        self.assertEqual([r["label"] for r in self.model()["blocks"]["facts"]["questions"]], [PRICE_Q])
        self.assertIn("The runs of market are read as successor's in the period(s) of 2026-09-30:", out)

    def test_the_method_slide_names_the_change_when_only_the_period_compared_with_holds_the_old_runs(self):
        self.replace("continue", "--date", CHANGE)
        self.build(DATE)
        m = self.model()
        self.assertEqual(m["changes"], [{"date": CHANGE, "before": BEFORE, "after": AFTER, "pooled": False}])
        self.assertIn("<p>From 19 October 2026 the questions are put to Orbit Reason, Zenith Answer; before, they were put "
                      "to Acme Chat, Orbit Reason. The earlier figures this report is compared with come from the answers "
                      "before.</p>", deck._method({}, m, deck.DECK["en"], "en"))
        self.assertIn("<p>Dal 19 ottobre 2026 le domande sono poste a Orbit Reason, Zenith Answer; prima erano poste a "
                      "Acme Chat, Orbit Reason. I dati precedenti con cui questo report è confrontato vengono dalle "
                      "risposte di prima.</p>", deck._method({}, m, deck.DECK["it"], "it"))

    def test_with_exclude_the_series_restarts_and_september_keeps_the_market_project(self):
        self.replace("exclude", "--date", CHANGE)
        self.build(DATE)
        self.assertEqual(list(self.period_file("2026-09-30")["projects"]), ["market"])
        comparison = self.period_file(DATE)["comparison"]
        self.assertEqual(list(self.period_file(DATE)["projects"]), ["successor"])
        self.assertNotIn("market", comparison["dimensions"])


class ContinueOtherRubricTest(ReplaceCase, unittest.TestCase):
    """The successor judges the price question under another rubric than the market project's runs were judged under,
    as its recorded version says: the market project's answers to it are left out, as a project's own runs judged under
    earlier criteria are."""

    def adopt_successor(self, key="successor", data=None, check=0):
        data = data or successor_project()
        price = data["project"]["dimensions"][0]["questions"][0]
        price["grading_rubric"] = {**price["grading_rubric"], "1": "another anchor"}
        return super().adopt_successor(key, data, check)

    def received(self, date, text):
        period = self.period_file(date)
        block = period["projects"]["successor"]
        return [block["dimensions"][d["key"]]["questions"][q["key"]]["total"]["received"]
                for d in period["asked"]["successor"] for q in d["questions"] if q["text"] == text]

    def test_the_old_projects_answers_to_it_are_left_out_and_the_operator_told(self):
        self.replace("continue", "--date", CHANGE)
        out = self.build(DATE).stdout
        self.assertEqual(self.received(DATE, PRICE_Q), [4])
        self.assertEqual(self.received(DATE, CHOICE_RESPACED), [8])
        self.assertIn(f"«{PRICE_Q}» is judged under other criteria in market than in successor: market's answers to it "
                      f"are left out of the period(s) of {DATE} (tell the operator).", out)
        [continued] = self.period_file(DATE)["continued"]
        self.assertEqual(continued["crossed"], {"prezzo-1": {"text": PRICE_Q, "runs": [9101, 9102]}})
        judged = {r["label"]: r["judged"] for r in self.model()["blocks"]["description"]["questions"]}
        self.assertEqual(judged[PRICE_Q], 4)

    def test_a_rebuilt_period_of_the_old_projects_runs_leaves_them_out_too(self):
        for n, started in enumerate(weekly("2026-09-07", 3)):
            self.ingest_market(9111 + n, started, rows())
        self.replace("continue", "--date", CHANGE)
        out = self.build(DATE).stdout
        self.assertEqual(self.received("2026-09-30", PRICE_Q), [])
        self.assertIn(f"are left out of the period(s) of 2026-09-30, {DATE} (tell the operator).", out)


class ContinueMatchingTest(StudyCase, unittest.TestCase):
    """How the old project's questions are matched to the successor's, against the versions the period reads."""

    def setUp(self):
        super().setUp()
        self.adopt_market(rows())

    def market_runs(self, also=None):
        """The market project's runs of 5 and 12 October; `also`, (topic, text), a question they answer besides."""
        for n in range(2):
            data = results(9101 + n, OCT[n], rows())
            if also:
                data["run"]["responses"] += [
                    {"id": (9101 + n) * 100 + 50 + i, "model_id": model, "question": also[1], "dimension": also[0],
                     "answer": "La migliore è Avoria.", "judge_score": 2, "sentiment": "positive", "sources": []}
                    for i, model in enumerate((GPT, GEM))]
            self.cli("ingest", "--study", self.study, "--project", "market",
                     "--results", self.save(f"m-{9101 + n}.json", data), check=0)

    def successor(self, dims, texts):
        self.cli("adopt", "--study", self.study, "--project", self.save("successor.json", successor_project(dims=dims)),
                 "--run", self.save("successor-run.json", successor_results(9300, "2026-10-18T06:00:00Z", texts=texts)),
                 "--key", "successor", check=0, at="2026-10-18T00:00:00Z")
        study = self.read("study.json")
        for theme in study["themes"]:
            theme["origins"] = theme.get("origins") or [{"kind": "client_issue", "detail": "Domande al servizio clienti, 2026"}]
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False, indent=2), encoding="utf-8")
        for n in range(2):
            self.cli("ingest", "--study", self.study, "--project", "successor", "--results",
                     self.save(f"s-{9301 + n}.json", successor_results(9301 + n, OCT[2 + n], texts=texts)), check=0)

    def received(self, text):
        period = self.period_file(DATE)
        block = period["projects"]["successor"]
        return [block["dimensions"][d["key"]]["questions"][q["key"]]["total"]["received"]
                for d in period["asked"]["successor"] for q in d["questions"] if q["text"] == text]

    def test_a_text_the_old_project_asks_under_two_topics_is_matched_by_topic_and_counted_once(self):
        # The market project asks its choice question under Scelta and, since a later version, under Lavoro too.
        changed = market_project()
        changed["project"]["dimensions"][2]["questions"].append(
            {"id": 804, "label": CHOICE_Q[:40], "question": CHOICE_Q, "grading_rubric": changed["project"]["dimensions"][
                0]["questions"][0]["grading_rubric"], "additional_instructions": ""})
        self.cli("detect", "--study", self.study, "--project", "market", "--saved", self.save("now.json", changed),
                 check=0, at="2026-10-01T00:00:00Z")
        self.market_runs(also=("Lavoro", CHOICE_Q))
        self.successor(SUCCESSOR_DIMS, (PRICE_Q, CHOICE_RESPACED, TASTE_Q))
        self.cli("replace", "--study", self.study, "--project", "market", "--by", "successor", "--series", "continue",
                 "--date", CHANGE, check=0)
        out = self.build(DATE).stdout
        # Scelta's: 4 answers of the successor and 4 of the market project; Lavoro's stays a row of the market project's.
        self.assertEqual(self.received(CHOICE_RESPACED), [8])
        self.assertEqual(self.received(CHOICE_Q), [4])
        self.assertIn(f"«{CHOICE_Q}» is asked under more than one topic", out)

    def test_a_question_the_successors_runs_were_not_asked_keeps_the_old_projects_answers(self):
        # The successor's runs in the period were asked no choice question: it added one on 30 October.
        self.market_runs()
        first = [d for d in SUCCESSOR_DIMS if d[1] != "Scelta"]
        self.successor(first, (PRICE_Q, TASTE_Q))
        self.cli("detect", "--study", self.study, "--project", "successor", "--saved",
                 self.save("now.json", successor_project()), check=0, at="2026-10-30T00:00:00Z")
        self.cli("replace", "--study", self.study, "--project", "market", "--by", "successor", "--series", "continue",
                 "--date", CHANGE, check=0)
        out = self.build(DATE).stdout
        self.assertEqual(self.received(CHOICE_Q), [4])
        self.assertEqual(self.received(PRICE_Q), [8])
        self.assertIn(f"stay rows of their own, with market's answers only: «{CHOICE_Q}», «{WORK_Q}»", out)


class ItalianElisionTest(unittest.TestCase):
    """Italian elides an article or a preposition before a date read with a vowel, the 8th (otto) and the 11th
    (undici): «dall'8», «dell'11», «l'8». English is unchanged."""

    def test_the_sentence_on_the_assistants_elides_dal(self):
        for day, said in (("2026-10-08", "Dall'8 ottobre 2026"), ("2026-10-11", "Dall'11 ottobre 2026"),
                          ("2026-10-01", "Dal 1° ottobre 2026"), ("2026-10-18", "Dal 18 ottobre 2026")):
            m = {"changes": [{"date": day, "before": BEFORE, "after": AFTER, "pooled": True}]}
            self.assertTrue(deck._changed_assistants(m, deck.DECK["it"], "it")[0].startswith(said + " le domande"))
        m = {"changes": [{"date": "2026-10-08", "before": BEFORE, "after": AFTER, "pooled": True}]}
        self.assertTrue(deck._changed_assistants(m, deck.DECK["en"], "en")[0].startswith("From 8 October 2026 the"))

    def test_the_slides_on_the_deck_before_elide_dal_del_and_il(self):
        doc = {"date": "2026-11-30", "earlier": {}}
        m = {"second": {"date": "2026-10-11", "rows": [], "actions": []}}
        changed = deck._changed_slide(doc, m, deck.DECK["it"], "it")
        self.assertIn("Cosa è cambiato dall'11 ottobre 2026", changed)
        earlier = deck._earlier_slide(doc, {"second": {"date": "2026-10-08", "rows": [], "actions": []}},
                                      deck.DECK["it"], "it")
        self.assertIn("Le azioni proposte l'8 ottobre 2026", earlier)
        self.assertIn("Il dato dell'8 ottobre 2026", earlier)
        self.assertNotIn(" il 8 ", earlier + changed)
        self.assertIn("What changed since 11 October 2026", deck._changed_slide(doc, m, deck.DECK["en"], "en"))

    def test_the_comparison_of_two_snapshots_elides_del(self):
        t = i18n.COMPARE["it"]
        self.assertEqual(i18n.fill(t["score"], "it", date=common.fmt_date("2026-11-11", "it")),
                         "Punteggio dell'11 novembre 2026")
        self.assertEqual(i18n.fill(t["presence"], "it", date=common.fmt_date("2026-11-08", "it")),
                         "Presenza dell'8 novembre 2026")
        self.assertEqual(i18n.fill(t["score"], "it", date=common.fmt_date("2026-11-18", "it")),
                         "Punteggio del 18 novembre 2026")
        self.assertEqual(i18n.fill(i18n.COMPARE["en"]["score"], "en", date="8 November 2026"), "Score on 8 November 2026")

class SameAudienceLabelTest(StudyCase, unittest.TestCase):
    """Two projects asking the same questions of the same people, side by side, with no replacement recorded: under
    `same_audience` their rows sharing a topic or a question carry the project's name."""

    def setUp(self):
        super().setUp()
        self.adopt_market(rows())
        self.ingest_market(9101, OCT[0], rows())
        self.adopt_audience("trade", 602, "Avenello · Chi lavora nel settore", 9201, OCT[0], rows())
        self.build(DATE)
        self.cli("deck", "--study", self.study, "--date", DATE, check=0)

    def page(self, same_audience):
        path = self.study / "reports" / f"{DATE}.deck.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["same_audience"] = same_audience
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return deck.page_of(self.study, DATE)[0]

    def test_rows_sharing_a_topic_carry_the_projects_name(self):
        page = self.page(True)
        self.assertIn("<div>Prezzo<small>Mercato</small></div>", page)
        self.assertIn("<div>Prezzo<small>Chi lavora nel settore</small></div>", page)
        self.assertNotIn("<div>Prezzo</div>", page)

    def test_rows_grouped_by_project_need_no_label(self):
        page = self.page(False)
        self.assertNotIn("<small>Mercato</small>", page)
        self.assertIn('<div class="group">Mercato</div>', page)


if __name__ == "__main__":
    unittest.main()
