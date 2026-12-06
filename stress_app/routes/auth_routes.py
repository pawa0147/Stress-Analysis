from __future__ import annotations

import hashlib
from functools import wraps
from typing import Callable

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

auth_bp = Blueprint("auth", __name__)


def login_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Authentication required."}), 401
            return redirect(url_for("auth.login_page"))
        return view(*args, **kwargs)

    return wrapped


def _auth_context() -> dict:
    fb = current_app.extensions["firebase_service"]
    return {
        "firebase_web_config": current_app.config["FIREBASE_WEB_CONFIG"],
        "firebase_ready": fb.firebase_ready,
        "web_auth_configured": fb.is_web_auth_configured(),
        "demo_fallback": fb.demo_fallback,
    }


@auth_bp.route("/login", methods=["GET"])
def login_page():
    if "user" in session:
        return redirect(url_for("assessment.assessment_page"))
    return render_template("auth/login.html", **_auth_context())


@auth_bp.route("/signup", methods=["GET"])
def signup_page():
    if "user" in session:
        return redirect(url_for("assessment.assessment_page"))
    return render_template("auth/signup.html", **_auth_context())


@auth_bp.route("/auth/session", methods=["POST"])
def create_firebase_session():
    fb = current_app.extensions["firebase_service"]
    payload = request.get_json(silent=True) or {}
    id_token = payload.get("idToken", "").strip()
    if not id_token:
        return jsonify({"ok": False, "error": "Missing Firebase ID token."}), 400

    try:
        user = fb.verify_id_token(id_token)
        fb.upsert_user_profile(user)
        session["user"] = user
        return jsonify({"ok": True, "redirect": url_for("assessment.assessment_page")})
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Token verification failed: {exc}"}), 401


@auth_bp.route("/auth/demo-login", methods=["POST"])
def demo_login():
    fb = current_app.extensions["firebase_service"]
    if fb.firebase_ready or not fb.demo_fallback:
        return jsonify({"ok": False, "error": "Demo login is disabled when Firebase is active."}), 403

    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    name = (payload.get("name") or "").strip()
    if not email or "@" not in email:
        return jsonify({"ok": False, "error": "Enter a valid email address."}), 400

    uid = "demo_" + hashlib.sha256(email.encode("utf-8")).hexdigest()[:16]
    user = {
        "uid": uid,
        "email": email,
        "name": name or email.split("@")[0],
        "provider": "local-demo",
        "is_demo": True,
    }
    fb.upsert_user_profile(user)
    session["user"] = user
    return jsonify({"ok": True, "redirect": url_for("assessment.assessment_page")})


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    if request.method == "POST" and request.is_json:
        return jsonify({"ok": True, "redirect": url_for("auth.login_page")})
    return redirect(url_for("auth.login_page"))
