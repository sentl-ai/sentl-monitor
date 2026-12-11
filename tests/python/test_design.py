"""The design route's script: `validate` (every refusal and warning), the judge instructions composed
from instructions and dated facts, `review`, and the lineage `revise` records."""

import json
import re
import unittest

from design_study import LONG, PRICE_FACT, clean_study, mutated, search_demand
from fixtures import GEM, GPT, NEW, REPO, StudyCase, models

from sentlmon import design


def dim(study, project, key):
    return next(d for d in study["projects"][0 if project == "brand" else 1]["dimensions"] if d["key"] == key)


def q(study, key):
    return next(x for p in study["projects"] for d in p["dimensions"] for x in d["questions"] if x["key"] == key)


class DesignCase(StudyCase):

    def put(self, study):
        (self.study / "study.json").write_text(json.dumps(study, ensure_ascii=False), encoding="utf-8")
        self.models = self.save("models.json", models())

    def validate(self, study, models_data=None):
        self.put(study)
        if models_data is not None:
            self.models = self.save("models.json", models_data)
        return self.cli("validate", "--study", self.study, "--models", self.models)


def drop_theme(study, key):
    study["themes"] = [t for t in study["themes"] if t["id"] != key]


def drop_dimension(study, key):
    study["projects"][0]["dimensions"] = [d for d in study["projects"][0]["dimensions"] if d["key"] != key]
    drop_theme(study, key)


def set_(path, value):
    def change(study):
        target = study
        for step in path[:-1]:
            target = target[step]
        target[path[-1]] = value
    return change


def twin_neutral(study):
    twin = q(study, "health-2")
    twin["framing"] = "neutral"
    twin.pop("pair")
    q(study, "health-1").pop("pair")


def no_judge_text(s):
    q(s, "health-1").update(instructions="")
    q(s, "health-1").pop("facts", None)


REFUSALS = {
    "a question without its text": (lambda s: q(s, "health-1").pop("text"), "health-1: text"),
    "a question with no judge instructions and no facts": (no_judge_text, "health-1: the judge has no instructions"),
    "rounds below one": (set_(["projects", 0, "rounds"], 0), "rounds"),
    "a schedule Sentl does not offer": (set_(["projects", 0, "schedule"], "hourly"), "schedule"),
    "a dimension name over 100 characters": (set_(["projects", 0, "dimensions", 0, "name"], LONG[:101]),
                                             "dimension name"),
    "a question label over 100 characters": (set_(["projects", 0, "dimensions", 0, "questions", 0, "label"], LONG[:101]),
                                             "health-1: label is 101 characters"),
    "a question over 500 characters": (lambda s: q(s, "health-1").update(text=LONG[:501]),
                                       "health-1: text is 501 characters"),
    "a rubric anchor over 300 characters": (lambda s: q(s, "health-1")["rubric"].update({"3": LONG[:301]}),
                                            "health-1: rubric anchor 3 is 301 characters"),
    "judge instructions over 500 characters": (lambda s: q(s, "health-1").update(instructions=LONG[:501]),
                                               "health-1: judge instructions"),
    "instructions that overflow only with their facts": (lambda s: q(s, "price-1").update(instructions=LONG[:470]),
                                                         "price-1: judge instructions"),
    "a fact valid from a day after its last": (
        lambda s: q(s, "price-1")["facts"][0].update(valid_from="2026-10-02", valid_to="2026-10-01"),
        "price-1: facts[0] valid_from 2026-10-02 is after valid_to 2026-10-01"),
    "a fact day that is not written YYYY-MM-DD": (lambda s: q(s, "price-1")["facts"][0].update(valid_to="end of 2026"),
                                                  "price-1: facts[0] valid_to 'end of 2026' is not a date"),
    "two facts of a question holding on the same days": (
        lambda s: q(s, "price-1")["facts"].append({**PRICE_FACT, "fact": "Avenello Original costs 2.30 USD per litre",
                                                   "current": ["2.30"], "outdated": ["2.10"], "valid_from": "2026-11-01"}),
        "price-1: facts[0] and facts[1] hold on the same days"),
    "former phrases that are not a list": (lambda s: q(s, "price-1")["facts"][0].update(former="no longer"),
                                           "price-1: facts[0] former must be a list of phrases"),
    "a conflict without its source": (
        lambda s: q(s, "price-1")["facts"][0].update(conflicts=[{"date": "2026-12-01", "text": "The page says 2.30"}]),
        "price-1: facts[0] conflicts"),
    "a dimension with no question": (lambda s: dim(s, "brand", "taste").update(questions=[]), "taste has no question"),
    "a dimension fed by no theme": (lambda s: drop_theme(s, "price"), "no theme feeds dimension price"),
    "a theme with no origin": (lambda s: next(t for t in s["themes"] if t["id"] == "price").update(origins=[]),
                               "theme price has no origin"),
    "an origin of an unknown kind": (lambda s: next(t for t in s["themes"] if t["id"] == "price")
                                     .update(origins=[{"kind": "rumour", "detail": "x"}]), "theme price has no origin"),
    "an alias of the subject in a question marked as naming no brand": (
        lambda s: q(s, "c-price-1").update(text="How much does Avenello cost per carton?"),
        "c-price-1 is marked as naming no brand but contains the alias Avenello"),
    "an alias of a foil in a question marked as naming no brand": (
        lambda s: q(s, "c-price-2").update(text="Is oat milk cheaper than dairy milk?"),
        "c-price-2 is marked as naming no brand but contains the alias dairy milk"),
    "search_lean negative without a positive question": (twin_neutral, "health leans negative but has no question"),
    "search_lean positive without a negative question": (
        lambda s: dim(s, "brand", "price").update(search_lean="positive"), "price leans positive but has no question"),
    "a pair across two dimensions": (lambda s: q(s, "price-1").update(pair="health-a", framing="neutral"),
                                     "pair health-a"),
    "a pair whose questions share a framing": (lambda s: q(s, "health-2").update(framing="negative"),
                                               "pair health-a: the two questions share a framing"),
    "a pair with one question": (lambda s: q(s, "health-2").pop("pair"), "pair health-a has 1 question"),
    "a duplicate question key": (lambda s: q(s, "taste-2").update(key="taste-1"), "duplicate key taste-1"),
    "a duplicate dimension key": (lambda s: dim(s, "brand", "taste").update(key="price"), "duplicate key price"),
    "a duplicate project key": (lambda s: s["projects"][1].update(key="brand"), "duplicate key brand"),
    "a key retired earlier and used again": (
        lambda s: dim(s, "brand", "taste").update(retired=[{"key": "taste-2", "text": "Old", "version": 2}]),
        "duplicate key taste-2"),
    "two questions with one text in a dimension": (
        lambda s: q(s, "taste-2").update(text="what does  Avenello oat milk taste like?"),
        "taste has two questions with the same text"),
    "two dimensions with one name in a project": (lambda s: dim(s, "brand", "taste").update(name="price"),
                                                  "two dimensions named price"),
    "a model Sentl no longer offers": (set_(["projects", 0, "models"], [GPT, "oldco/legacy-7b"]),
                                       "oldco/legacy-7b is not in list-ai-models"),
    "a narrative without a research question": (lambda s: s["narrative"].pop("research_question"),
                                                "narrative.research_question"),
    "a narrative without a purpose": (set_(["narrative", "purpose"], " "), "narrative.purpose"),
    "an audience without its reason": (set_(["narrative", "audience"], {"choice": "personas", "reason": ""}),
                                       "narrative.audience"),
    "an audience that is not one of the four": (set_(["narrative", "audience", "choice"], "everyone"),
                                                "narrative.audience"),
    "a persona missing when personas ask": (lambda s: q(s, "price-1").pop("persona"), "price-1: persona"),
    "a persona outside the study's personas": (lambda s: q(s, "price-1").update(persona="runner"),
                                               "price-1: persona runner is not in personas"),
    "a persona of the list without its situation": (lambda s: s["personas"][0].pop("situation"),
                                                    "persona parent: situation"),
    "two personas with one id": (lambda s: s["personas"][1].update(id="parent"), "duplicate persona id parent"),
    "personas that are not a list": (set_(["personas"], {"parent": {}}), "personas must be a list"),
    "a suggestion with no search demand in the folder": (
        lambda s: q(s, "health-1").update(suggestion="oat milk bad for you"),
        "health-1: suggestion «oat milk bad for you» is not in search-demand.json"),
    "a project without its question": (lambda s: s["projects"][0].pop("question"), "project brand has no question"),
    "a project without its decision": (set_(["projects", 1, "decision"], ""), "project category has no decision"),
}

WARNINGS = {
    "fewer than five dimensions in a project": (lambda s: drop_dimension(s, "taste"),
                                                "project brand has 4 dimensions"),
    "fewer than two questions in a dimension": (lambda s: dim(s, "brand", "taste")["questions"].pop(),
                                                "dimension taste has 1 question (two or three are expected)"),
    "more than three questions in a dimension": (
        lambda s: dim(s, "brand", "taste")["questions"].extend(
            {**q(s, "taste-1"), "key": f"taste-{n}", "text": f"Is Avenello oat milk good, take {n}?"} for n in (3, 4)),
        "dimension taste has 4 questions (two or three are expected)"),
    "a project that mixes branded and unbranded questions": (lambda s: q(s, "c-price-1").update(branded=True),
                                                             "project category mixes"),
    "models of one family in a project": (set_(["projects", 0, "models"], [GPT]),
                                         "project brand asks models of one family (acme): two families or more "
                                         "are expected"),
    "fewer than three answers per question and model in a report period": (
        set_(["projects", 0, "schedule"], "monthly"), "project brand gives 1 answer per question and model"),
}


class ValidateTest(DesignCase, unittest.TestCase):

    def test_the_clean_study_validates_with_no_warning(self):
        proc = self.validate(clean_study())
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("  warning:", proc.stdout)
        self.assertIn("validate passed", proc.stdout)

    def test_each_refusal_has_a_fixture_that_exits_1_and_names_the_problem(self):
        for name, (change, expected) in REFUSALS.items():
            with self.subTest(name):
                proc = self.validate(mutated(change))
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(expected, proc.stdout)
                self.assertIn("validate failed", proc.stdout)

    def test_each_warning_has_a_fixture_that_exits_0_and_names_the_warning(self):
        for name, (change, expected) in WARNINGS.items():
            with self.subTest(name):
                proc = self.validate(mutated(change))
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertIn(f"warning: {expected}", proc.stdout)

    def test_margins_must_be_positive_numbers_and_may_be_left_out(self):
        self.assertEqual(self.validate(mutated(lambda s: s.update(margins={"mean": 0.5}))).returncode, 0)
        for margins, expected in (({"mean": 0}, "margins.mean is 0: write a positive number"),
                                  ({"share": -0.1}, "margins.share is -0.1: write a positive number"),
                                  ({"mean": "0.3"}, "margins.mean is '0.3': write a positive number"),
                                  ({"presence": 0.1}, "margins.presence is not a margin")):
            with self.subTest(margins):
                proc = self.validate(mutated(lambda s, m=margins: s.update(margins=m)))
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertIn(expected, proc.stdout)

    def test_a_study_written_before_personas_keeps_its_free_text_personas(self):
        def before(study):
            study.pop("personas")
            for item in (x for p in study["projects"] for d in p["dimensions"] for x in d["questions"]):
                item["persona"] = "a shopper comparing plant drinks"
        proc = self.validate(mutated(before))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("  warning:", proc.stdout)

    def test_with_a_mixed_audience_a_persona_must_be_in_the_list_and_may_be_left_out(self):
        def mixed(study):
            study["narrative"]["audience"]["choice"] = "mixed"
            q(study, "price-2").pop("persona")
        self.assertEqual(self.validate(mutated(mixed)).returncode, 0)
        proc = self.validate(mutated(lambda s: (mixed(s), q(s, "price-1").update(persona="runner"))))
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("price-1: persona runner is not in personas", proc.stdout)

    def validate_suggestion(self, suggestion):
        (self.study / "search-demand.json").write_text(json.dumps(search_demand()), encoding="utf-8")
        return self.validate(mutated(lambda s: q(s, "health-1").update(suggestion=suggestion)))

    def test_a_suggestion_recorded_under_a_theme_or_a_persona_passes_after_folding(self):
        for suggestion in ("oat milk bad for you", "Oat Milk Bad For Kidneys", "oat milk for toddlers safe"):
            with self.subTest(suggestion):
                proc = self.validate_suggestion(suggestion)
                self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_a_suggestion_google_never_gave_is_refused(self):
        proc = self.validate_suggestion("oat milk cures colds")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("health-1: suggestion «oat milk cures colds» is not in search-demand.json", proc.stdout)

    def test_with_a_generic_audience_a_persona_is_not_read_against_the_list(self):
        def generic(study):
            study["narrative"]["audience"]["choice"] = "generic_consumer"
            q(study, "price-1").update(persona="runner")
        self.assertEqual(self.validate(mutated(generic)).returncode, 0)

    def test_two_facts_of_a_question_on_days_that_do_not_overlap_pass(self):
        def dated(study):
            first = q(study, "price-1")["facts"][0]
            first["valid_to"] = "2026-10-31"
            q(study, "price-1")["facts"].append({**PRICE_FACT, "fact": "Avenello Original costs 2.30 USD per litre",
                                                 "current": ["2.30"], "outdated": ["2.10"], "valid_from": "2026-11-01",
                                                 "verified_at": "2026-12-01", "former": ["used to cost"],
                                                 "conflicts": [{"date": "2026-12-02", "text": "The shop lists 2.20",
                                                                "source": "https://shop.example/avenello"}]})
        proc = self.validate(mutated(dated))
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_a_question_with_facts_and_no_instructions_passes(self):
        study = clean_study()
        item = q(study, "health-1")
        item.update(instructions="", facts=[dict(PRICE_FACT)])
        proc = self.validate(study)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_every_problem_is_listed_not_only_the_first(self):
        def change(study):
            q(study, "health-1").pop("text")
            drop_theme(study, "price")
        proc = self.validate(mutated(change))
        self.assertIn("health-1: text", proc.stdout)
        self.assertIn("no theme feeds dimension price", proc.stdout)

    def test_a_question_over_the_limit_by_one_character_is_accepted_at_the_limit(self):
        proc = self.validate(mutated(lambda s: q(s, "health-1").update(text=LONG[:500])))
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_a_kind_that_is_neither_study_nor_snapshot_is_refused(self):
        proc = self.validate(mutated(lambda s: s.update(kind="survey")))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("survey", proc.stderr)

    def test_a_missing_study_is_refused_with_exit_2(self):
        self.models = self.save("models.json", models())
        self.cli("validate", "--study", self.study, "--models", self.models, check=2)

    def test_a_models_file_that_is_not_list_ai_models_is_refused_with_exit_5(self):
        proc = self.validate(clean_study(), {"researcher_models": {GPT: {"credits": 2}}})
        self.assertEqual(proc.returncode, 5, proc.stderr)


class ComposeTest(unittest.TestCase):

    def test_instructions_and_dated_facts_are_joined_in_one_text(self):
        text = design.compose_instructions("Score 1 when the answer states an outdated price.", [PRICE_FACT])
        self.assertTrue(text.startswith("Score 1 when the answer states an outdated price."))
        for part in ("Avenello Original costs 2.10 USD per litre", "avenello.example/prices", "2026-10-01",
                     "2.10", "1.90"):
            self.assertIn(part, text)

    def test_the_composed_text_of_the_clean_study_is_within_500_characters(self):
        for p in clean_study()["projects"]:
            for d in p["dimensions"]:
                for item in d["questions"]:
                    text = design.compose_instructions(item["instructions"], item.get("facts"))
                    self.assertLessEqual(len(text), 500, item["key"])

    def test_a_dated_fact_tells_the_judge_its_days(self):
        text = design.compose_instructions("", [{**PRICE_FACT, "valid_from": "2026-11-01", "valid_to": "2027-01-31",
                                                 "verified_at": "2026-12-01", "former": ["used to cost"]}])
        self.assertIn("valid from 2026-11-01 to 2027-01-31", text)
        self.assertNotIn("2026-12-01", text)
        self.assertNotIn("used to cost", text)
        self.assertNotIn("valid", design.compose_instructions("", [PRICE_FACT]))

    def test_a_question_without_facts_sends_its_instructions_as_written(self):
        self.assertEqual(design.compose_instructions("Judge on grounds.", None), "Judge on grounds.")
        self.assertEqual(design.compose_instructions("Judge on grounds.", []), "Judge on grounds.")

    def test_facts_without_instructions_start_with_the_facts(self):
        text = design.compose_instructions("", [PRICE_FACT])
        self.assertTrue(text.startswith("Facts"), text)

    def test_composition_is_not_cut_to_fit_so_validate_can_refuse_it(self):
        text = design.compose_instructions("y" * 480, [PRICE_FACT])
        self.assertGreater(len(text), 500)


class ReviewTest(DesignCase, unittest.TestCase):

    def review(self, study=None, demand=True, models_data=None):
        self.put(study or clean_study())
        if models_data is not None:
            self.models = self.save("models.json", models_data)
        if demand:
            (self.study / "search-demand.json").write_text(json.dumps(search_demand()), encoding="utf-8")
        return self.cli("review", "--study", self.study, "--models", self.models)

    def test_it_writes_study_review_and_prints_the_same_text(self):
        proc = self.review()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((self.study / "study-review.md").read_text(encoding="utf-8").strip(), proc.stdout.strip())

    def test_a_theme_that_feeds_two_dimensions_is_listed_with_both_keys(self):
        study = clean_study()
        keys = [d["key"] for p in study["projects"] for d in p["dimensions"]]
        theme = study["themes"][0]
        other = next(k for k in keys if k != theme["dimension"])
        theme["dimension"] = [theme["dimension"], other]
        out = self.review(study).stdout
        self.assertIn(f"(dimensions {theme['dimension'][0]}, {other}):", out)
        self.assertNotIn("['", out)

    def test_it_prints_the_narrative(self):
        out = self.review().stdout
        for part in ("## Narrative", "What are people who ask an AI assistant about oat milk",
                     "to decide which pages to write", "personas", "A parent and an athlete",
                     "Two projects: with the brand and without it", "stance"):
            self.assertIn(part, out)

    def test_it_prints_the_theme_inventory_with_origins_and_search_demand(self):
        out = self.review().stdout
        self.assertIn("## Theme inventory", out)
        self.assertIn("Customer-service questions, 2026", out)
        self.assertIn("2 distinct suggestions", out)
        self.assertIn("oat milk bad for you", out)

    def test_it_says_when_no_search_demand_was_collected(self):
        out = self.review(demand=False).stdout
        self.assertIn("No search demand was collected", out)

    def test_it_prints_projects_and_dimensions_with_their_question_counts(self):
        out = self.review().stdout
        self.assertIn("## Projects and dimensions", out)
        self.assertIn("Avenello · With the brand", out)
        self.assertIn("Which claims on product pages to correct", out)
        self.assertIn("Acme Chat", out)
        self.assertIn("Health: 2 questions", out)

    def test_it_prints_every_question_with_persona_framing_and_rubric(self):
        out = self.review().stdout
        self.assertIn("## Questions", out)
        for project in clean_study()["projects"]:
            for d in project["dimensions"]:
                for item in d["questions"]:
                    self.assertIn(item["text"], out)
        for part in ("persona: parent", "framing: negative", "names the brand: no",
                     "5. Favourable, with grounds from a named source", "Gives a doubtful or mixed account",
                     "Avenello Original costs 2.10 USD per litre", "Score 1 when the answer states an outdated price."):
            self.assertIn(part, out)

    def persona_blocks(self, out):
        """The review's Personas section, one block per persona, keyed by the persona's label."""
        section = out.split("## Personas", 1)[1].split("\n## ", 1)[0]
        return {b.split(" (", 1)[0]: b for b in re.split(r"^- ", section, flags=re.M)[1:]}

    def test_it_prints_each_persona_with_its_situation_and_its_questions(self):
        blocks = self.persona_blocks(self.review().stdout)
        self.assertEqual(list(blocks), ["A parent choosing for a child", "An amateur athlete",
                                        "A café owner buying for the bar"])
        parent = blocks["A parent choosing for a child"]
        for part in ("buys a plant drink for a child with a lactose intolerance", "which oat drink to put in the cart",
                     "health-1: Is Avenello oat milk bad for you?", "c-health-1: Is oat milk bad for you?",
                     "availability-2: Is Avenello oat milk sold in my supermarket?"):
            self.assertIn(part, parent)
        self.assertNotIn("price-1", parent)
        self.assertIn("price-1: How much does Avenello oat milk cost?", blocks["A café owner buying for the bar"])

    def test_each_persona_shows_its_search_evidence_or_says_it_has_none(self):
        blocks = self.persona_blocks(self.review().stdout)
        self.assertIn("2 distinct suggestions", blocks["A parent choosing for a child"])
        self.assertIn("without search evidence", blocks["An amateur athlete"])
        self.assertIn("without search evidence", blocks["A café owner buying for the bar"])
        self.assertNotIn("without search evidence", blocks["A parent choosing for a child"])

    def test_a_study_without_a_personas_list_has_no_personas_section(self):
        out = self.review(mutated(lambda s: s.pop("personas"))).stdout
        self.assertNotIn("## Personas", out)

    def test_the_credit_estimate_comes_from_the_models_tariffs(self):
        out = self.review().stdout
        self.assertIn("## Credit estimate", out)
        # 10 questions x 1 round x (2 + 3 credits) in each project.
        self.assertIn("project brand: 50 credits per run", out)
        self.assertIn("project category: 50 credits per run", out)
        self.assertIn("100 credits per run", out)
        # a weekly schedule read monthly is four runs.
        self.assertIn("200 credits per report period", out)
        self.assertIn("Judging costs no credits", out)

    def test_each_project_shows_each_model_with_its_tariff_and_the_credits_of_one_run(self):
        study = mutated(lambda s: s["projects"][1].update(rounds=2, models=[GPT, NEW]))
        out = self.review(study).stdout
        brand, category = out.split("### Avenello · With the brand")[1].split("### Avenello · Without the brand")
        # 10 questions x 1 round x 2 credits, and x 3 credits.
        self.assertIn("- Models: Acme Chat, 2 credits per call, 20 per run; Orbit Reason, 3 credits per call, "
                      "30 per run", brand)
        # Projects of one study may ask other models: 10 questions x 2 rounds x 1 credit.
        self.assertIn("- Models: Acme Chat, 2 credits per call, 40 per run; Zenith Answer, 1 credit per call, "
                      "20 per run", category.split("## Questions")[0])

    def test_the_estimate_gives_the_credits_per_30_days_from_the_schedule(self):
        study = mutated(lambda s: s["projects"][1].update(schedule="daily"))
        out = self.review(study).stdout
        # A weekly project runs 4.3 times in 30 days, a daily one 30 times.
        self.assertIn("project brand: 50 credits per run (10 questions x 1 round x 5 credits across 2 models); "
                      "200 credits per report period (4 runs); 215 credits per 30 days (4.3 runs)", out)
        self.assertIn("project category: 50 credits per run (10 questions x 1 round x 5 credits across 2 models); "
                      "1500 credits per report period (30 runs); 1500 credits per 30 days (30 runs)", out)
        self.assertIn("all projects: 100 credits per run; 1700 credits per report period; 1715 credits per 30 days", out)

    def test_without_the_organizations_credits_the_review_says_where_they_come_from(self):
        out = self.review().stdout
        self.assertIn("--monthly-credits and --credits-available", out)
        self.assertIn("get-organization-tool", out)

    def test_the_monthly_budget_is_set_against_the_plan_and_the_credits_available(self):
        self.put(clean_study())
        out = self.cli("review", "--study", self.study, "--models", self.models, "--monthly-credits", "1000",
                       "--credits-available", "250", check=0).stdout
        self.assertIn("- per 30 days: 430 credits, 43% of the 1000 the plan gives", out)
        self.assertIn("- available now: 250 credits, enough for 2 runs of every project (100 credits), not for 30 "
                      "days (430 credits)", out)

    def test_a_budget_over_the_plan_and_the_credits_available_is_said_plainly(self):
        self.put(clean_study())
        out = self.cli("review", "--study", self.study, "--models", self.models, "--monthly-credits", "400",
                       "--credits-available", "80", check=0).stdout
        self.assertIn("- per 30 days: 430 credits, over the 400 the plan gives", out)
        self.assertIn("- available now: 80 credits, not enough for one run of every project (100 credits)", out)

    def test_the_estimate_follows_the_tariff_and_the_rounds(self):
        study = mutated(lambda s: s["projects"][0].update(rounds=2, models=[GPT, NEW]))
        out = self.review(study).stdout
        # 10 questions x 2 rounds x (2 + 1) credits.
        self.assertIn("project brand: 60 credits per run", out)

    def test_a_model_with_no_tariff_is_refused(self):
        proc = self.review(models_data={"researcher_models": {GPT: {"name": "Acme Chat"}, GEM: {"name": "Orbit Reason", "credits": 3}}})
        self.assertEqual(proc.returncode, 2)
        self.assertIn("credits", proc.stderr)

    def test_a_study_that_fails_validation_is_not_reviewed(self):
        proc = self.review(mutated(lambda s: drop_theme(s, "price")))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no theme feeds dimension price", proc.stderr)
        self.assertFalse((self.study / "study-review.md").exists())


class ReviseTest(DesignCase, unittest.TestCase):

    def revise(self, new, *extra):
        previous = self.save("previous.json", clean_study())
        self.put(new)
        return self.cli("revise", "--study", self.study, "--previous", previous, *extra)

    def test_a_reworded_question_keeps_its_key_and_records_reworded(self):
        proc = self.revise(mutated(lambda s: q(s, "price-1").update(text="What does Avenello oat milk cost per litre?")))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        item = q(self.read("study.json"), "price-1")
        self.assertEqual(item["text"], "What does Avenello oat milk cost per litre?")
        self.assertEqual(item["lineage"][-1], {"version": 2, "change": "reworded"})
        self.assertIn("price-1 reworded", proc.stdout)

    def test_a_question_with_a_new_intent_gets_a_new_key_and_the_old_key_is_retired(self):
        new = mutated(lambda s: q(s, "price-1").update(text="Is Avenello oat milk cheaper than Avoria?"))
        proc = self.revise(new, "--new-intent", "price-1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("ignored", proc.stdout)
        study = self.read("study.json")
        price = dim(study, "brand", "price")
        self.assertEqual([x["key"] for x in price["questions"]], ["price-3", "price-2"])
        self.assertEqual(price["questions"][0]["lineage"], [{"version": 2, "change": "new_intent", "replaces": "price-1"}])
        self.assertEqual(price["retired"], [{"key": "price-1", "text": "How much does Avenello oat milk cost?", "version": 2}])
        self.assertEqual(self.validate(study).returncode, 0)

    def test_a_retired_key_is_never_given_again(self):
        first = mutated(lambda s: q(s, "price-1").update(text="Is Avenello oat milk cheaper than Avoria?"))
        self.revise(first, "--new-intent", "price-1")
        revised = self.read("study.json")
        previous = self.save("previous.json", revised)
        q(revised, "price-3")["text"] = "Which is cheaper, Avenello oat milk or Avoria?"
        self.put(revised)
        self.cli("revise", "--study", self.study, "--previous", previous, "--new-intent", "price-3", check=0)
        keys = [x["key"] for x in dim(self.read("study.json"), "brand", "price")["questions"]]
        self.assertEqual(keys, ["price-4", "price-2"])

    def test_a_changed_rubric_or_fact_is_criteria_and_keeps_the_key(self):
        proc = self.revise(mutated(lambda s: q(s, "price-1")["facts"][0].update(current=["2.20"])))
        self.assertEqual(q(self.read("study.json"), "price-1")["lineage"][-1], {"version": 2, "change": "criteria"})
        self.assertIn("price-1: rubric, judge instructions or facts changed", proc.stdout)

    def test_a_fact_checked_against_its_page_is_no_change_of_criteria(self):
        proc = self.revise(mutated(lambda s: q(s, "price-1")["facts"][0].update(
            verified_at="2026-12-01", conflicts=[{"date": "2026-12-02", "text": "The shop lists 2.20",
                                                  "source": "https://shop.example/avenello"}])))
        self.assertEqual(len(q(self.read("study.json"), "price-1")["lineage"]), 1)
        self.assertNotIn("price-1", proc.stdout)

    def test_a_reworded_question_whose_rubric_also_changed_records_both(self):
        def change(s):
            q(s, "taste-1").update(text="How does Avenello oat milk taste?")
            q(s, "taste-1")["rubric"]["5"] = "Favourable, with a named source"
        self.revise(mutated(change))
        self.assertEqual([e["change"] for e in q(self.read("study.json"), "taste-1")["lineage"][1:]],
                         ["reworded", "criteria"])

    def test_a_question_removed_from_the_study_is_retired(self):
        self.revise(mutated(lambda s: dim(s, "brand", "taste")["questions"].pop()))
        taste = dim(self.read("study.json"), "brand", "taste")
        self.assertEqual([r["key"] for r in taste["retired"]], ["taste-2"])

    def test_nothing_changed_writes_nothing(self):
        proc = self.revise(clean_study())
        self.assertIn("unchanged", proc.stdout)
        self.assertEqual(self.read("study.json"), clean_study())

    def test_new_intent_on_a_question_that_was_not_reworded_is_ignored_and_said(self):
        proc = self.revise(clean_study(), "--new-intent", "price-1")
        self.assertIn("--new-intent price-1 ignored", proc.stdout)
        self.assertEqual(self.read("study.json"), clean_study())

    def test_a_dry_run_lists_the_changes_and_writes_nothing(self):
        new = mutated(lambda s: q(s, "price-1").update(text="What does Avenello oat milk cost per litre?"))
        proc = self.revise(new, "--dry-run")
        self.assertIn("Dry run", proc.stdout)
        self.assertEqual(self.read("study.json"), new)

    def test_a_new_question_is_recorded_as_created_in_the_new_version(self):
        def change(s):
            dim(s, "brand", "taste")["questions"].append(
                {**q(s, "taste-1"), "key": "taste-3", "text": "Is Avenello oat milk sweet?",
                 "lineage": [{"version": 1, "change": "created"}]})
        self.revise(mutated(change))
        self.assertEqual(q(self.read("study.json"), "taste-3")["lineage"], [{"version": 2, "change": "created"}])


class CatalogueTest(unittest.TestCase):

    TEXT = (REPO / "skills" / "sentl-monitor" / "design" / "catalogue.md").read_text(encoding="utf-8")

    def entries(self):
        parts = re.split(r"(?m)^### `([a-z-]+)`\n", self.TEXT)
        return dict(zip(parts[1::2], parts[2::2]))

    def test_every_entry_gives_its_axis_patterns_anchors_and_facts(self):
        entries = self.entries()
        self.assertGreaterEqual(len(entries), 8)
        for entry_id, body in entries.items():
            for field in ("- Axis:", "- Patterns:", "- Anchors:", "- Facts:"):
                self.assertIn(field, body, entry_id)

    def test_it_defines_the_stance_and_fidelity_axes_with_five_anchors_each(self):
        for axis in ("stance", "fidelity"):
            table = self.TEXT.split(f"**{axis}.**")[1].split("\n\n")[1]
            self.assertEqual(len(re.findall(r"(?m)^\| [1-5] \|", table)), 5, axis)

    def test_the_catalogue_names_a_recommendation_entry_that_names_no_brand(self):
        self.assertIn("Names the subject: no", self.entries()["recommendation"])


if __name__ == "__main__":
    unittest.main()
