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


def _safe_next_url(candidate: str | None) -> str | None:
    if not candidate:
        return None
    candidate = candidate.strip()
    if candidate.startswith("/") and not candidate.startswith("//"):
        return candidate
    return None


def login_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Authentication required."}), 401
            session["next_url"] = _safe_next_url(request.full_path.rstrip("?"))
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
    next_arg = _safe_next_url(request.args.get("next"))
    if next_arg:
        session["next_url"] = next_arg
    return render_template("auth/login.html", **_auth_context())


@auth_bp.route("/signup", methods=["GET"])
def signup_page():
    if "user" in session:
        return redirect(url_for("assessment.assessment_page"))
    next_arg = _safe_next_url(request.args.get("next"))
    if next_arg:
        session["next_url"] = next_arg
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
        next_url = _safe_next_url(session.pop("next_url", None))
        session.permanent = True
        session["user"] = user
        return jsonify({"ok": True, "redirect": next_url or url_for("assessment.index")})
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Token verification failed: {exc}"}), 401


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    if request.method == "POST" and request.is_json:
        return jsonify({"ok": True, "redirect": url_for("assessment.index")})
    return redirect(url_for("assessment.index"))
