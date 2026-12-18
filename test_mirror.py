import unittest, scorer

STRONG = ("I think the redesign helped, because weekly users rose 12% (measured), but I am assuming nothing else changed. "
          "I would be wrong if a control group also grew. However, a seasonal bump is the strongest objection, and I would check last year's data.")
WEAK = "Yes it worked."


class T(unittest.TestCase):
    def test_strong_beats_weak(self):
        self.assertGreater(scorer.score("evidence", STRONG)["total"], scorer.score("evidence", WEAK)["total"])

    def test_short_answer_capped(self):
        self.assertLessEqual(scorer.score("evidence", "because 12% assume wrong")["total"], 1)

    def test_transfer_has_no_hints(self):
        self.assertEqual(len(scorer.prompts_for("evidence", "name_assumption", "transfer")), 1)
        self.assertEqual(len(scorer.prompts_for("evidence", "name_assumption", "baseline")), 1)
        self.assertEqual(len(scorer.prompts_for("evidence", "name_assumption", "practice")), 3)

    def test_improvement_needs_transfer_gain(self):
        self.assertTrue(scorer.improved(0, 2))
        self.assertFalse(scorer.improved(2, 2))
        self.assertFalse(scorer.improved(0, 1))

    def test_every_skill_has_three_scenarios(self):
        for k in scorer.SKILLS:
            self.assertEqual(len(scorer.SCENARIOS[k]), 3)


if __name__ == "__main__":
    unittest.main()
