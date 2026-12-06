from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials, firestore

_LOCK = threading.Lock()


class FirebaseService:
    """Handles Firebase Admin auth/Firestore persistence with optional local demo fallback."""

    def __init__(self, config: Any) -> None:
        self.config = config
        self.db = None
        self.firebase_ready = False
        self.demo_fallback = bool(getattr(config, "ENABLE_DEMO_FALLBACK", True))
        self.local_file = Path(config.LOCAL_RECORDS_FILE)
        self._init_firebase()

    def _init_firebase(self) -> None:
        raw_json = getattr(self.config, "FIREBASE_SERVICE_ACCOUNT_JSON", "") or ""
        if raw_json.strip():
            try:
                info = json.loads(raw_json)
                if not firebase_admin._apps:
                    cred = credentials.Certificate(info)
                    firebase_admin.initialize_app(cred)
                self.db = firestore.client()
                self.firebase_ready = True
                return
            except Exception:
                self.firebase_ready = False

        cred_path = Path(self.config.FIREBASE_CREDENTIALS_PATH)
        if not cred_path.is_absolute():
            cred_path = Path(self.config.BASE_DIR) / cred_path

        if not cred_path.exists():
            self.firebase_ready = False
            return

        if not firebase_admin._apps:
            cred = credentials.Certificate(str(cred_path))
            firebase_admin.initialize_app(cred)

        self.db = firestore.client()
        self.firebase_ready = True

    def is_web_auth_configured(self) -> bool:
        web = self.config.FIREBASE_WEB_CONFIG
        return bool(web.get("apiKey") and web.get("authDomain") and web.get("projectId"))

    def verify_id_token(self, id_token: str) -> dict[str, Any]:
        if not self.firebase_ready:
            raise RuntimeError("Firebase Admin SDK is not initialized.")
        decoded = fb_auth.verify_id_token(id_token)
        return {
            "uid": decoded["uid"],
            "email": decoded.get("email", ""),
            "name": decoded.get("name") or decoded.get("email", "User").split("@")[0],
            "provider": decoded.get("firebase", {}).get("sign_in_provider", "firebase"),
            "is_demo": False,
        }

    def _read_local(self) -> dict[str, Any]:
        self.local_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.local_file.exists():
            return {"users": {}}
        with self.local_file.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_local(self, data: dict[str, Any]) -> None:
        self.local_file.parent.mkdir(parents=True, exist_ok=True)
        with self.local_file.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

    def upsert_user_profile(self, user: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        uid = user["uid"]
        if self.firebase_ready and not user.get("is_demo"):
            ref = self.db.collection("users").document(uid)
            snap = ref.get()
            payload = {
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
            return

        if not self.demo_fallback:
            raise RuntimeError("Demo fallback disabled and Firebase Admin unavailable.")

        with _LOCK:
            store = self._read_local()
            users = store.setdefault("users", {})
            existing = users.get(uid, {})
            users[uid] = {
                "email": user.get("email", existing.get("email", "")),
                "display_name": user.get("name", existing.get("display_name", "Demo User")),
                "auth_provider": user.get("provider", "demo"),
                "created_at": existing.get("created_at", now),
                "updated_at": now,
                "last_dass_item_ids": existing.get("last_dass_item_ids", []),
                "total_assessments": existing.get("total_assessments", 0),
                "assessments": existing.get("assessments", []),
            }
            self._write_local(store)

    def get_user_profile(self, uid: str, is_demo: bool = False) -> dict[str, Any]:
        if self.firebase_ready and not is_demo:
            snap = self.db.collection("users").document(uid).get()
            return snap.to_dict() if snap.exists else {}

        with _LOCK:
            store = self._read_local()
            profile = dict(store.get("users", {}).get(uid, {}))
            profile.pop("assessments", None)
            return profile

    def get_user_assessments(self, uid: str, is_demo: bool = False) -> list[dict[str, Any]]:
        if self.firebase_ready and not is_demo:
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

        with _LOCK:
            store = self._read_local()
            records = list(store.get("users", {}).get(uid, {}).get("assessments", []))
            records.sort(key=lambda r: str(r.get("created_at", "")))
            return records

    def save_assessment(
        self,
        uid: str,
        assessment_record: dict[str, Any],
        asked_item_ids: list[int],
        is_demo: bool = False,
    ) -> str:
        assessment_id = assessment_record.get("id") or uuid.uuid4().hex[:12]
        assessment_record["id"] = assessment_id
        now = assessment_record.get("created_at") or datetime.now(timezone.utc).isoformat()
        assessment_record["created_at"] = now

        if self.firebase_ready and not is_demo:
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

        if not self.demo_fallback:
            raise RuntimeError("Demo fallback disabled and Firebase Admin unavailable.")

        with _LOCK:
            store = self._read_local()
            users = store.setdefault("users", {})
            user_doc = users.setdefault(
                uid,
                {
                    "email": "",
                    "display_name": "Demo User",
                    "auth_provider": "demo",
                    "created_at": now,
                    "assessments": [],
                },
            )
            assessments = user_doc.setdefault("assessments", [])
            assessments.append(assessment_record)
            user_doc["last_dass_item_ids"] = asked_item_ids
            user_doc["last_assessment_at"] = now
            user_doc["total_assessments"] = len(assessments)
            user_doc["updated_at"] = now
            self._write_local(store)
            return assessment_id

    def get_assessment_by_id(
        self, uid: str, assessment_id: str, is_demo: bool = False
    ) -> dict[str, Any] | None:
        if self.firebase_ready and not is_demo:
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

        with _LOCK:
            store = self._read_local()
            for rec in store.get("users", {}).get(uid, {}).get("assessments", []):
                if rec.get("id") == assessment_id:
                    return rec
            return None
