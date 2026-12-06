import unittest

from stress_app.services.dass_service import (
    FORM_A_IDS,
    FORM_B_IDS,
    ITEM_MAP,
    score_dass_responses,
    select_dass_questions,
)


class TestDassService(unittest.TestCase):
    def test_first_visit_uses_form_a_and_second_uses_form_b_no_overlap(self):
        v1 = select_dass_questions(previous_item_ids=None, visit_number=1)
        self.assertEqual(v1["item_ids"], FORM_A_IDS)
        self.assertEqual(len(v1["questions"]), 21)

        v2 = select_dass_questions(previous_item_ids=v1["item_ids"], visit_number=2)
        self.assertEqual(v2["item_ids"], FORM_B_IDS)
        self.assertEqual(set(v1["item_ids"]).intersection(set(v2["item_ids"])), set())

    def test_visit_three_and_four_remain_balanced_and_avoid_immediate_repeats(self):
        v3 = select_dass_questions(previous_item_ids=FORM_B_IDS, visit_number=3, seed=11)
        self.assertEqual(len(v3["item_ids"]), 21)
        counts = {"depression": 0, "anxiety": 0, "stress": 0}
        for item_id in v3["item_ids"]:
            counts[ITEM_MAP[item_id]["subscale"]] += 1
        self.assertEqual(counts, {"depression": 7, "anxiety": 7, "stress": 7})

        v4 = select_dass_questions(previous_item_ids=v3["item_ids"], visit_number=4, seed=22)
        self.assertEqual(set(v3["item_ids"]).intersection(set(v4["item_ids"])), set())

    def test_scoring_and_severity_cutoffs(self):
        responses = {}
        for item_id in FORM_A_IDS:
            subscale = ITEM_MAP[item_id]["subscale"]
            if subscale == "stress":
                responses[item_id] = 2  # sum=14 -> *2 = 28 (Severe)
            elif subscale == "anxiety":
                responses[item_id] = 1  # sum=7 -> *2 = 14 (Moderate)
            else:
                responses[item_id] = 0  # sum=0 -> *2 = 0 (Normal)

        result = score_dass_responses(responses)
        self.assertEqual(result["stress_score"], 28)
        self.assertEqual(result["anxiety_score"], 14)
        self.assertEqual(result["depression_score"], 0)
        self.assertEqual(result["severity"]["stress"], "Severe")
        self.assertEqual(result["severity"]["anxiety"], "Moderate")
        self.assertEqual(result["severity"]["depression"], "Normal")
        self.assertEqual(result["overall_dass_severity"], "Severe")

    def test_incomplete_submission_raises(self):
        with self.assertRaises(ValueError):
            score_dass_responses({1: 2, 2: 1})


if __name__ == "__main__":
    unittest.main()
