"""A name inside a longer listed name counts for the longer one, and a foil can be the category's own word (DEVPLAN M56)."""

import unittest

from design_study import clean_study, mutated
from sentlmon.common import first_mention, folded
from sentlmon.period import Reader
from test_design import DesignCase, q

SUBJECT = "Valle Avena Superiore"
CATEGORY = {"id": "avena", "label": "Avena", "aliases": ["Avena"], "category": True}
CLASSICA = {"id": "avena-classica", "label": "Avena Classica", "aliases": ["Avena Classica"]}
STUDY = {"subject": {"aliases": [SUBJECT]}, "foils": [CATEGORY, CLASSICA]}


class FirstMentionTest(unittest.TestCase):

    def test_an_occurrence_inside_a_longer_other_name_does_not_count(self):
        text = folded("Il Valle Avena Superiore, poi un Avena.")
        self.assertEqual(first_mention(text, ["Avena"]), text.index("avena"))
        self.assertEqual(first_mention(text, ["Avena"], [SUBJECT]), text.index("un avena") + 3)
        self.assertIsNone(first_mention(folded("Il Valle Avena Superiore."), ["Avena"], [SUBJECT]))

    def test_a_name_that_holds_the_other_one_is_not_masked_by_it(self):
        text = folded("Il Valle Avena Superiore.")
        self.assertEqual(first_mention(text, [SUBJECT], ["Avena"]), text.index("valle"))

    def test_the_longer_name_is_found_folded_and_on_word_boundaries(self):
        self.assertIsNone(first_mention(folded("VALLE AVENA SUPERIORE è premiato."), ["Avena"], [SUBJECT]))
        text = folded("Una Valle Avena Superiorex e un Avena.")
        self.assertEqual(first_mention(text, ["Avena"], [SUBJECT]), text.index("avena"))


class ReaderTest(unittest.TestCase):

    reader = Reader(STUDY)

    def test_an_answer_naming_only_the_subject_counts_for_the_subject_and_no_foil(self):
        answer = "Il Valle Avena Superiore è il più premiato della zona."
        self.assertEqual(self.reader.position(answer), 1)
        self.assertEqual(self.reader.foils_named(answer), [])

    def test_an_answer_naming_the_longer_foil_counts_for_that_foil_alone(self):
        answer = "Per tutti i giorni va bene un Avena Classica."
        self.assertIsNone(self.reader.position(answer))
        self.assertEqual(self.reader.foils_named(answer), ["Avena Classica"])

    def test_the_categorys_word_on_its_own_counts_for_the_category_foil(self):
        answer = "Con il pesce scegli un buon Avena, fresco."
        self.assertIsNone(self.reader.position(answer))
        self.assertEqual(self.reader.foils_named(answer), ["Avena"])

    def test_the_position_counts_only_the_foils_named_before_the_subject_outside_longer_names(self):
        self.assertEqual(self.reader.position("Un Avena Classica costa meno del Valle Avena Superiore."), 2)
        self.assertEqual(self.reader.position("Il Valle Avena Superiore batte ogni altro Avena."), 1)
        answer = "Meglio di un Avena qualunque: il Valle Avena Superiore, poi l'Avena Classica."
        self.assertEqual(self.reader.position(answer), 2)
        self.assertEqual(self.reader.foils_named(answer), ["Avena", "Avena Classica"])

    def test_two_aliases_of_one_party_need_no_rule(self):
        reader = Reader({"subject": {"aliases": [SUBJECT, "Avena Superiore"]}, "foils": [CLASSICA]})
        self.assertEqual(reader.position("Un Avena Superiore giovane."), 1)
        self.assertEqual(reader.position("Il Valle Avena Superiore."), 1)

    def test_a_former_name_inside_a_foils_longer_name_is_not_the_subject(self):
        study = {"subject": {"aliases": [SUBJECT, "Avena Superiore"], "former": ["Avena Superiore"]},
                 "foils": [{"id": "nuova", "label": "Nuova Avena Superiore", "aliases": ["Nuova Avena Superiore"]}]}
        reader = Reader(study)
        self.assertTrue(reader.former_only("Un Avena Superiore giovane."))
        self.assertFalse(reader.former_only("La Nuova Avena Superiore è giovane."))


def category_foil(study):
    study["foils"].append({"id": "oat", "label": "oat milk", "aliases": ["oat milk"], "category": True})


class CategoryFoilDesignTest(DesignCase, unittest.TestCase):

    def test_an_unbranded_question_may_name_a_category_foil(self):
        proc = self.validate(mutated(category_foil))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("validate passed", proc.stdout)

    def test_the_same_foil_without_category_is_refused_there(self):
        proc = self.validate(mutated(lambda s: s["foils"].append({"id": "oat", "label": "oat milk",
                                                                   "aliases": ["oat milk"]})))
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("c-health-1 is marked as naming no brand but contains the alias oat milk", proc.stdout)

    def test_another_foil_or_the_subject_is_still_refused(self):
        for text, alias in (("Is oat milk cheaper than dairy milk?", "dairy milk"),
                            ("How much does Avenello oat milk cost per carton?", "Avenello")):
            with self.subTest(alias):
                study = clean_study()
                category_foil(study)
                q(study, "c-price-2").update(text=text)
                proc = self.validate(study)
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertIn(f"c-price-2 is marked as naming no brand but contains the alias {alias}", proc.stdout)


if __name__ == "__main__":
    unittest.main()
