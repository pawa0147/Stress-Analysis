import tempfile
import unittest
from pathlib import Path

from stress_app import create_app
from stress_app.services.dass_service import FORM_A_IDS, FORM_B_IDS


class TestFlaskFourStageFlow(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.records_file = Path(self.tmp_dir.name) / "test_records.json"
        self.app = create_app(
            {
                "TESTING": True,
                "FIREBASE_CREDENTIALS_PATH": str(Path(self.tmp_dir.name) / "nonexistent.json"),
                "ENABLE_DEMO_FALLBACK": True,
                "LOCAL_RECORDS_FILE": str(self.records_file),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_health_and_auth_guards(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["models_ready"])

        unauth_page = self.client.get("/assessment")
        self.assertEqual(unauth_page.status_code, 302)

        unauth_api = self.client.post("/api/assess", json={})
        self.assertEqual(unauth_api.status_code, 401)

        self.assertEqual(self.client.get("/login").status_code, 200)
        self.assertEqual(self.client.get("/signup").status_code, 200)

    def test_end_to_end_two_visits_question_rotation_and_parallel_inference(self):
        login_resp = self.client.post(
            "/auth/demo-login",
            json={"email": "tester@example.com", "name": "Tester"},
        )
        self.assertEqual(login_resp.status_code, 200)
        assess_page = self.client.get("/assessment")
        self.assertEqual(assess_page.status_code, 200)
        assess_html = assess_page.get_data(as_text=True)
        self.assertIn('data-step="0"', assess_html)
        self.assertIn('data-step="3"', assess_html)
        self.assertIn('id="processing-overlay"', assess_html)
        self.assertIn('id="mobile-nav-drawer"', assess_html)

        q1 = self.client.get("/api/dass-questions").get_json()
        self.assertEqual(q1["visit_number"], 1)
        self.assertEqual(q1["item_ids"], FORM_A_IDS)

        responses_1 = {str(item_id): 2 for item_id in q1["item_ids"]}
        assess_1 = self.client.post(
            "/api/assess",
            json={
                "responses": responses_1,
                "text": "My boss keeps adding urgent deadlines at work and I am overwhelmed about paying bills.",
                "form_variant": q1["form_variant"],
            },
        )
        self.assertEqual(assess_1.status_code, 200)
        body_1 = assess_1.get_json()
        self.assertTrue(body_1["ok"])
        self.assertEqual(body_1["result"]["parallel_timing"]["execution_mode"], "concurrent_parallel")
        self.assertFalse(body_1["result"]["longterm_snapshot"]["is_returning_user"])

        report_page = self.client.get(body_1["report_url"])
        self.assertEqual(report_page.status_code, 200)

        q2 = self.client.get("/api/dass-questions").get_json()
        self.assertEqual(q2["visit_number"], 2)
        self.assertEqual(q2["item_ids"], FORM_B_IDS)
        self.assertEqual(set(q1["item_ids"]).intersection(set(q2["item_ids"])), set())

        responses_2 = {str(item_id): 1 for item_id in q2["item_ids"]}
        assess_2 = self.client.post(
            "/api/assess",
            json={
                "responses": responses_2,
                "text": "Things at work felt calmer today and I managed to finish my tasks on time.",
                "form_variant": q2["form_variant"],
            },
        )
        self.assertEqual(assess_2.status_code, 200)
        body_2 = assess_2.get_json()
        self.assertTrue(body_2["result"]["longterm_snapshot"]["is_returning_user"])
        self.assertEqual(body_2["result"]["longterm_snapshot"]["visit_number"], 2)
        self.assertEqual(body_2["result"]["longterm_snapshot"]["trend"], "Improving")

        report_page_2 = self.client.get(body_2["report_url"])
        self.assertEqual(report_page_2.status_code, 200)
        r2_html = report_page_2.get_data(as_text=True)
        self.assertIn("report-trend-chart", r2_html)
        self.assertLess(r2_html.index('id="stage-1-eval"'), r2_html.index('id="stage-23-eval"'))
        self.assertLess(r2_html.index('id="stage-23-eval"'), r2_html.index('id="stage-4-eval"'))
        self.assertLess(r2_html.index('id="stage-4-eval"'), r2_html.index('id="aggregated-score-section"'))

        models_page = self.client.get("/models")
        self.assertEqual(models_page.status_code, 200)
        self.assertIn("eval-radar-chart", models_page.get_data(as_text=True))

        models_api = self.client.get("/api/models-evaluation")
        self.assertEqual(models_api.status_code, 200)
        bench = models_api.get_json()["benchmarks"]
        for key in ("sad_cause", "sad_severity", "dreaddit_stress", "dreaddit_category"):
            self.assertIn(key, bench)

        hist_page = self.client.get("/history")
        self.assertEqual(hist_page.status_code, 200)
        self.assertIn('data-label="Final Risk"', hist_page.get_data(as_text=True))
        hist_api = self.client.get("/api/history").get_json()
        self.assertEqual(len(hist_api["assessments"]), 2)

        happy_res = self.client.post(
            "/api/assess",
            json={
                "responses": {str(item_id): 0 for item_id in self.client.get("/api/dass-questions").get_json()["item_ids"]},
                "text": "I am happy",
                "form_variant": "Rotated",
            },
        )
        self.assertEqual(happy_res.status_code, 200)
        happy_data = happy_res.get_json()["result"]
        self.assertFalse(happy_data["dreaddit"]["is_stressed"])
        self.assertEqual(happy_data["sad"]["predicted_cause"], "No Active Stressor")
        self.assertLess(happy_data["final_report"]["composite_risk_score"], 15.0)
        self.assertEqual(happy_data["final_risk_level"], "Low")
        self.assertEqual(self.client.get("/logout").status_code, 302)


if __name__ == "__main__":
    unittest.main()
