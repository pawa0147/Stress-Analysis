import unittest

from stress_app.services.report_service import build_final_report


class TestReportService(unittest.TestCase):
    def test_critical_risk_and_safety_guidance(self):
        dass = {
            "stress_score": 38,
            "anxiety_score": 24,
            "depression_score": 28,
            "severity": {
                "stress": "Extremely Severe",
                "anxiety": "Extremely Severe",
                "depression": "Extremely Severe",
            },
        }
        sad = {
            "predicted_cause": "Family Issues",
            "estimated_severity": 8.4,
        }
        dreaddit = {
            "is_stressed": True,
            "stress_status": "Stressed",
            "stress_probability": 92.0,
            "predicted_category": "domesticviolence",
            "category_display": "Domestic Violence & Safety",
        }
        longterm = {
            "is_returning_user": True,
            "chronic_stress_flag": True,
            "trend": "Worsening",
        }

        report = build_final_report(dass, sad, dreaddit, longterm)
        self.assertEqual(report["final_risk_level"], "Critical")
        self.assertGreaterEqual(report["composite_risk_score"], 72.0)
        self.assertLessEqual(report["composite_risk_score"], 100.0)
        self.assertIn("score_breakdown", report)
        self.assertEqual(report["score_breakdown"]["stage4_chronic_adjustment"], 8.0)
        self.assertTrue(any("helpline" in r.lower() for r in report["recommendations"]))
        self.assertIn("not a medical diagnosis", report["disclaimer"].lower())

    def test_low_risk_baseline(self):
        dass = {
            "stress_score": 4,
            "anxiety_score": 2,
            "depression_score": 2,
            "severity": {"stress": "Normal", "anxiety": "Normal", "depression": "Normal"},
        }
        sad = {"predicted_cause": "Work", "estimated_severity": 1.5}
        dreaddit = {
            "is_stressed": False,
            "stress_status": "Not Stressed",
            "stress_probability": 12.0,
            "predicted_category": "relationships",
            "category_display": "Relationships & Interpersonal",
        }
        longterm = {"is_returning_user": False, "chronic_stress_flag": False, "trend": "Baseline Recorded"}

        report = build_final_report(dass, sad, dreaddit, longterm)
        self.assertEqual(report["final_risk_level"], "Low")
        self.assertLess(report["composite_risk_score"], 28.0)


if __name__ == "__main__":
    unittest.main()
