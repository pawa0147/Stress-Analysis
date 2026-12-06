import base64
import copy
import json
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path

from stress_app import create_app
from stress_app.services.dass_service import FORM_A_IDS, FORM_B_IDS
from stress_app.services.firebase_service import FirebaseService


class _FakeFirebaseService:
    """In-memory Firebase/Firestore test double for Flask route tests."""

    def __init__(self) -> None:
        self.firebase_ready = True
        self.init_error = None
        self.users: dict[str, dict] = {}
        self.assessments: dict[str, list[dict]] = {}

    def is_web_auth_configured(self) -> bool:
        return True

    def verify_id_token(self, id_token: str) -> dict:
        if id_token != "valid-test-token":
            raise ValueError("Invalid ID token")
        return {
            "uid": "user_test_1",
            "email": "tester@example.com",
            "name": "Tester",
            "provider": "password",
        }

    def upsert_user_profile(self, user: dict) -> None:
        uid = user["uid"]
        existing = self.users.get(uid, {})
        existing.update(
            {
                "email": user.get("email", ""),
                "display_name": user.get("name", "User"),
                "auth_provider": user.get("provider", "firebase"),
            }
        )
        existing.setdefault("last_dass_item_ids", [])
        existing.setdefault("total_assessments", 0)
        self.users[uid] = existing

    def get_user_profile(self, uid: str) -> dict:
        return copy.deepcopy(self.users.get(uid, {}))

    def get_user_assessments(self, uid: str) -> list[dict]:
        return copy.deepcopy(self.assessments.get(uid, []))

    def save_assessment(self, uid: str, assessment_record: dict, asked_item_ids: list[int]) -> str:
        rec = copy.deepcopy(assessment_record)
        assessment_id = rec.get("id") or uuid.uuid4().hex[:12]
        rec["id"] = assessment_id
        rec["created_at"] = rec.get("created_at") or datetime.now(timezone.utc).isoformat()
        self.assessments.setdefault(uid, []).append(rec)

        profile = self.users.setdefault(uid, {})
        profile["last_dass_item_ids"] = list(asked_item_ids)
        profile["last_assessment_at"] = rec["created_at"]
        profile["total_assessments"] = len(self.assessments[uid])
        return assessment_id

    def get_assessment_by_id(self, uid: str, assessment_id: str) -> dict | None:
        for item in self.assessments.get(uid, []):
            if item.get("id") == assessment_id:
                return copy.deepcopy(item)
        return None


class TestFlaskFourStageFlow(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.app = create_app(
            {
                "TESTING": True,
                "FIREBASE_SERVICE_ACCOUNT_JSON": "",
                "FIREBASE_CREDENTIALS_PATH": str(Path(self.tmp_dir.name) / "nonexistent.json"),
                "FIREBASE_WEB_CONFIG": {
                    "apiKey": "test-api-key",
                    "authDomain": "test.firebaseapp.com",
                    "projectId": "test-project",
                    "storageBucket": "test.appspot.com",
                    "messagingSenderId": "123456",
                    "appId": "1:123456:web:abc",
                },
            }
        )
        self.fake_fb = _FakeFirebaseService()
        self.app.extensions["firebase_service"] = self.fake_fb
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_service_account_env_parser_supports_raw_and_base64(self):
        sample = {"type": "service_account", "project_id": "demo-proj", "private_key": "k\\nline"}
        raw_str = json.dumps(sample)
        b64_str = base64.b64encode(raw_str.encode("utf-8")).decode("ascii")

        self.assertEqual(FirebaseService._parse_service_account_env(raw_str), sample)
        self.assertEqual(FirebaseService._parse_service_account_env(b64_str), sample)

    def test_health_auth_guards_and_no_demo_route(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["models_ready"])

        self.assertEqual(self.client.get("/assessment").status_code, 302)
        self.assertEqual(self.client.post("/api/assess", json={}).status_code, 401)
        self.assertEqual(self.client.post("/auth/demo-login", json={"email": "a@b.com"}).status_code, 404)

        login_html = self.client.get("/login").get_data(as_text=True)
        signup_html = self.client.get("/signup").get_data(as_text=True)
        self.assertIn("Sign in with Email", login_html)
        self.assertNotIn("demo_auth", login_html)
        self.assertIn("Create Account", signup_html)
        self.assertNotIn("demo_auth", signup_html)

    def test_end_to_end_two_visits_question_rotation_and_parallel_inference(self):
        bad_session = self.client.post("/auth/session", json={"idToken": ""})
        self.assertEqual(bad_session.status_code, 400)

        login_resp = self.client.post("/auth/session", json={"idToken": "valid-test-token"})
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

        self.assertEqual(self.client.get(body_1["report_url"]).status_code, 200)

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
