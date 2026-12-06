import unittest

from stress_app.services.longterm_service import analyze_longterm_stress


class TestLongTermService(unittest.TestCase):
    def _make_record(self, date, stress, anxiety, depression, cause="Work", stressed=True):
        return {
            "created_at": date,
            "dass": {
                "stress_score": stress,
                "anxiety_score": anxiety,
                "depression_score": depression,
            },
            "sad": {
                "predicted_cause": cause,
                "estimated_severity": 5.0,
            },
            "dreaddit": {
                "is_stressed": stressed,
                "predicted_category": "anxiety",
            },
            "final_risk_level": "Moderate",
        }

    def test_baseline_first_visit(self):
        res = analyze_longterm_stress([], self._make_record("2026-12-01T10:00:00Z", 12, 6, 4))
        self.assertFalse(res["is_returning_user"])
        self.assertEqual(res["visit_number"], 1)
        self.assertEqual(res["trend"], "Baseline Recorded")
        self.assertFalse(res["chronic_stress_flag"])

    def test_worsening_and_chronic_detection(self):
        past = [
            self._make_record("2026-12-01T10:00:00Z", 20, 10, 10, cause="Work"),
            self._make_record("2026-12-03T10:00:00Z", 22, 12, 12, cause="Work"),
        ]
        curr = self._make_record("2026-12-05T10:00:00Z", 30, 14, 14, cause="Financial Problem")
        res = analyze_longterm_stress(past, curr)
        self.assertTrue(res["is_returning_user"])
        self.assertEqual(res["visit_number"], 3)
        self.assertEqual(res["trend"], "Worsening")
        self.assertTrue(res["chronic_stress_flag"])
        self.assertEqual(res["stress_delta_prev"], 8)
        self.assertEqual(res["recurring_causes"][0]["name"], "Work")

    def test_improving_trend(self):
        past = [
            self._make_record("2026-12-01T10:00:00Z", 28, 12, 10, cause="School"),
            self._make_record("2026-12-04T10:00:00Z", 22, 10, 8, cause="School"),
        ]
        curr = self._make_record("2026-12-08T10:00:00Z", 12, 6, 4, cause="School", stressed=False)
        res = analyze_longterm_stress(past, curr)
        self.assertEqual(res["trend"], "Improving")
        self.assertEqual(res["stress_delta_prev"], -10)


if __name__ == "__main__":
    unittest.main()
