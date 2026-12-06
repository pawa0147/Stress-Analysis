from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, current_app, jsonify, render_template, session

from stress_app.routes.auth_routes import login_required
from stress_app.services.longterm_service import analyze_longterm_stress

history_bp = Blueprint("history", __name__)


def _load_evaluation_data() -> tuple[dict, dict]:
    models_dir = Path(current_app.config["SAVED_MODELS_DIR"])
    bench_path = models_dir / "evaluation_benchmarks.json"
    manifest_path = models_dir / "model_manifest.json"

    benchmarks = (
        json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else {}
    )
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    )
    return benchmarks, manifest


@history_bp.route("/history", methods=["GET"])
@login_required
def history_page():
    user = session["user"]
    fb = current_app.extensions["firebase_service"]
    records = fb.get_user_assessments(user["uid"], is_demo=user.get("is_demo", False))
    longterm = analyze_longterm_stress(records)
    return render_template(
        "history.html",
        user=user,
        records=list(reversed(records)),
        longterm=longterm,
        firebase_ready=fb.firebase_ready,
    )


@history_bp.route("/models", methods=["GET"])
@login_required
def models_page():
    benchmarks, manifest = _load_evaluation_data()
    return render_template(
        "models.html",
        user=session["user"],
        benchmarks=benchmarks,
        manifest=manifest,
    )


@history_bp.route("/api/models-evaluation", methods=["GET"])
@login_required
def api_models_evaluation():
    benchmarks, manifest = _load_evaluation_data()
    return jsonify({"ok": True, "benchmarks": benchmarks, "manifest": manifest})


@history_bp.route("/api/history", methods=["GET"])
@login_required
def api_history():
    user = session["user"]
    fb = current_app.extensions["firebase_service"]
    records = fb.get_user_assessments(user["uid"], is_demo=user.get("is_demo", False))
    longterm = analyze_longterm_stress(records)
    return jsonify({"ok": True, "longterm": longterm, "assessments": records})


@history_bp.route("/health", methods=["GET"])
def health():
    fb = current_app.extensions["firebase_service"]
    text_svc = current_app.extensions["text_service"]
    return jsonify(
        {
            "status": "ok",
            "models_ready": text_svc.is_ready,
            "model_error": text_svc.load_error,
            "firebase_ready": fb.firebase_ready,
            "demo_fallback": fb.demo_fallback,
        }
    )
