from __future__ import annotations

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
        "firebase_error": fb.init_error,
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


@auth_bp.route("/account", methods=["GET"])
@login_required
def account_page():
    user = session["user"]
    total_checkins = 0
    try:
        fb = current_app.extensions["firebase_service"]
        if fb.firebase_ready:
            total_checkins = len(fb.get_user_assessments(user["uid"]))
    except Exception:
        total_checkins = 0
    return render_template("auth/account.html", user=user, total_checkins=total_checkins)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    if request.method == "POST" and request.is_json:
        return jsonify({"ok": True, "redirect": url_for("auth.login_page")})
    return redirect(url_for("auth.login_page"))
