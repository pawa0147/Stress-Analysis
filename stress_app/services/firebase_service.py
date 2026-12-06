from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials, firestore


class FirebaseService:
    """Handles Firebase Admin ID-token verification and Cloud Firestore persistence."""

    def __init__(self, config: Any) -> None:
        self.config = config
        self.db = None
        self.firebase_ready = False
        self.init_error: str | None = None
        self._init_firebase()

    @staticmethod
    def _parse_service_account_env(raw_value: str) -> dict[str, Any]:
        cleaned = raw_value.strip().strip("'\"")
        if cleaned.startswith("{"):
            return json.loads(cleaned)
        decoded = base64.b64decode(cleaned).decode("utf-8")
        return json.loads(decoded)

    def _init_firebase(self) -> None:
        raw_env = getattr(self.config, "FIREBASE_SERVICE_ACCOUNT_JSON", "") or ""
        if raw_env.strip():
            try:
                info = self._parse_service_account_env(raw_env)
                if not firebase_admin._apps:
                    cred = credentials.Certificate(info)
                    firebase_admin.initialize_app(cred)
                self.db = firestore.client()
                self.firebase_ready = True
                self.init_error = None
                return
            except Exception as exc:
                self.firebase_ready = False
                self.init_error = f"Invalid FIREBASE_SERVICE_ACCOUNT_JSON: {exc}"
                return

        cred_path = Path(self.config.FIREBASE_CREDENTIALS_PATH)
        if not cred_path.is_absolute():
            cred_path = Path(self.config.BASE_DIR) / cred_path

        if not cred_path.exists():
            self.firebase_ready = False
            self.init_error = (
                f"Firebase Admin credentials not found at {cred_path} "
                "and FIREBASE_SERVICE_ACCOUNT_JSON is empty."
            )
            return

        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate(str(cred_path))
                firebase_admin.initialize_app(cred)
            self.db = firestore.client()
            self.firebase_ready = True
            self.init_error = None
        except Exception as exc:
            self.firebase_ready = False
            self.init_error = str(exc)

    def is_web_auth_configured(self) -> bool:
        web = self.config.FIREBASE_WEB_CONFIG
        return bool(web.get("apiKey") and web.get("authDomain") and web.get("projectId"))

    def _require_ready(self) -> None:
        if not self.firebase_ready or self.db is None:
            raise RuntimeError(self.init_error or "Firebase Admin SDK is not initialized.")

    def verify_id_token(self, id_token: str) -> dict[str, Any]:
        self._require_ready()
        decoded = fb_auth.verify_id_token(id_token)
        return {
            "uid": decoded["uid"],
            "email": decoded.get("email", ""),
            "name": decoded.get("name") or decoded.get("email", "User").split("@")[0],
            "provider": decoded.get("firebase", {}).get("sign_in_provider", "firebase"),
        }

    def upsert_user_profile(self, user: dict[str, Any]) -> None:
        self._require_ready()
        now = datetime.now(timezone.utc).isoformat()
        uid = user["uid"]
        ref = self.db.collection("users").document(uid)
        snap = ref.get()
        payload: dict[str, Any] = {
            "email": user.get("email", ""),
            "display_name": user.get("name", "User"),
            "auth_provider": user.get("provider", "firebase"),
            "updated_at": now,
        }
        if not snap.exists:
            payload["created_at"] = now
            payload["last_dass_item_ids"] = []
            payload["total_assessments"] = 0
        ref.set(payload, merge=True)

    def get_user_profile(self, uid: str) -> dict[str, Any]:
        self._require_ready()
        snap = self.db.collection("users").document(uid).get()
        return snap.to_dict() if snap.exists else {}

    def get_user_assessments(self, uid: str) -> list[dict[str, Any]]:
        self._require_ready()
        docs = (
            self.db.collection("users")
            .document(uid)
            .collection("assessments")
            .order_by("created_at")
            .stream()
        )
        records = []
        for doc in docs:
            item = doc.to_dict()
            item["id"] = doc.id
            records.append(item)
        return records

    def save_assessment(
        self,
        uid: str,
        assessment_record: dict[str, Any],
        asked_item_ids: list[int],
    ) -> str:
        self._require_ready()
        assessment_id = assessment_record.get("id") or uuid.uuid4().hex[:12]
        assessment_record["id"] = assessment_id
        now = assessment_record.get("created_at") or datetime.now(timezone.utc).isoformat()
        assessment_record["created_at"] = now

        user_ref = self.db.collection("users").document(uid)
        user_ref.collection("assessments").document(assessment_id).set(assessment_record)
        user_ref.set(
            {
                "last_dass_item_ids": asked_item_ids,
                "last_assessment_at": now,
                "total_assessments": firestore.Increment(1),
                "updated_at": now,
            },
            merge=True,
        )
        return assessment_id

    def get_assessment_by_id(self, uid: str, assessment_id: str) -> dict[str, Any] | None:
        self._require_ready()
        snap = (
            self.db.collection("users")
            .document(uid)
            .collection("assessments")
            .document(assessment_id)
            .get()
        )
        if not snap.exists:
            return None
        data = snap.to_dict()
        data["id"] = snap.id
        return data
