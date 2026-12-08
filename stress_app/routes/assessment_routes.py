from __future__ import annotations

from datetime import datetime, timezone

from flask import (
    Blueprint,
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from stress_app.routes.auth_routes import login_required
from stress_app.services.dass_service import score_dass_responses, select_dass_questions
from stress_app.services.longterm_service import analyze_longterm_stress
from stress_app.services.report_service import build_final_report

assessment_bp = Blueprint("assessment", __name__)


@assessment_bp.route("/")
def index():
    latest_record = None
    longterm = None
    user = session.get("user")
    if user:
        try:
            fb = current_app.extensions["firebase_service"]
            if fb.firebase_ready:
                records = fb.get_user_assessments(user["uid"])
                if records:
                    latest_record = records[-1]
                    longterm = analyze_longterm_stress(records)
        except Exception:
            latest_record = None
            longterm = None
    return render_template(
        "home.html",
        user=user,
        latest_record=latest_record,
        longterm=longterm,
    )


@assessment_bp.route("/intro", methods=["GET"])
def intro_page():
    return render_template("intro.html", user=session.get("user"))


@assessment_bp.route("/favicon.ico")
def favicon():
    return ("", 204)


def _get_user_dass_bundle(uid: str) -> tuple[dict, int]:
    fb = current_app.extensions["firebase_service"]
    profile = fb.get_user_profile(uid)
    past = fb.get_user_assessments(uid)
    prev_ids = profile.get("last_dass_item_ids") or (
        past[-1].get("dass", {}).get("item_ids", []) if past else []
    )
    visit_number = len(past) + 1
    bundle = select_dass_questions(previous_item_ids=prev_ids, visit_number=visit_number)
    return bundle, visit_number


@assessment_bp.route("/assessment", methods=["GET"])
@login_required
def assessment_page():
    user = session["user"]
    fb = current_app.extensions["firebase_service"]
    text_svc = current_app.extensions["text_service"]
    bundle, visit_number = _get_user_dass_bundle(user["uid"])
    return render_template(
        "assessment.html",
        user=user,
        visit_number=visit_number,
        dass_bundle=bundle,
        models_ready=text_svc.is_ready,
        model_error=text_svc.load_error,
        firebase_ready=fb.firebase_ready,
    )


@assessment_bp.route("/api/dass-questions", methods=["GET"])
@login_required
def api_dass_questions():
    user = session["user"]
    bundle, visit_number = _get_user_dass_bundle(user["uid"])
    return jsonify({"ok": True, "visit_number": visit_number, **bundle})


@assessment_bp.route("/api/assess", methods=["POST"])
@login_required
def api_run_assessment():
    user = session["user"]
    uid = user["uid"]

    payload = request.get_json(silent=True) or {}
    responses = payload.get("responses") or {}
    text = (payload.get("text") or "").strip()
    form_variant = payload.get("form_variant") or "Rotated DASS-42 (21-Item)"
    raw_duration = payload.get("duration_seconds")
    duration_seconds = None
    if isinstance(raw_duration, (int, float)) and raw_duration >= 0:
        duration_seconds = int(round(raw_duration))

    fb = current_app.extensions["firebase_service"]
    text_svc = current_app.extensions["text_service"]

    if not text_svc.is_ready:
        return jsonify({"ok": False, "error": text_svc.load_error or "Models not trained yet."}), 503

    try:
        dass_result = score_dass_responses(responses)
        dass_result["form_variant"] = form_variant
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    try:
        parallel_result = text_svc.predict_simultaneous(text)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Inference failed: {exc}"}), 500

    sad_result = parallel_result["sad"]
    dreaddit_result = parallel_result["dreaddit"]

    past_records = fb.get_user_assessments(uid)
    created_at = datetime.now(timezone.utc).isoformat()

    provisional_record = {
        "created_at": created_at,
        "dass": dass_result,
        "sad": sad_result,
        "dreaddit": dreaddit_result,
    }

    longterm_result = analyze_longterm_stress(past_records, current_assessment=provisional_record)
    final_report = build_final_report(dass_result, sad_result, dreaddit_result, longterm_result)

    record_to_save = {
        "created_at": created_at,
        "duration_seconds": duration_seconds,
        "input_text_preview": text[:280],
        "dass": dass_result,
        "sad": sad_result,
        "dreaddit": dreaddit_result,
        "parallel_timing": {
            "execution_mode": parallel_result["execution_mode"],
            "total_parallel_ms": parallel_result["total_parallel_ms"],
        },
        "longterm_snapshot": {
            "visit_number": longterm_result["visit_number"],
            "is_returning_user": longterm_result["is_returning_user"],
            "trend": longterm_result["trend"],
            "stress_delta_prev": longterm_result["stress_delta_prev"],
            "chronic_stress_flag": longterm_result["chronic_stress_flag"],
            "rolling_avg_stress": longterm_result["rolling_avg_stress"],
            "recurring_causes": longterm_result["recurring_causes"],
            "summary_text": longterm_result["summary_text"],
        },
        "final_report": final_report,
        "final_risk_level": final_report["final_risk_level"],
    }

    assessment_id = fb.save_assessment(
        uid=uid,
        assessment_record=record_to_save,
        asked_item_ids=dass_result["item_ids"],
    )

    return jsonify(
        {
            "ok": True,
            "assessment_id": assessment_id,
            "report_url": url_for("assessment.view_report", assessment_id=assessment_id),
            "result": {
                **record_to_save,
                "longterm_full": longterm_result,
            },
        }
    )


@assessment_bp.route("/report/<assessment_id>", methods=["GET"])
@login_required
def view_report(assessment_id: str):
    user = session["user"]
    fb = current_app.extensions["firebase_service"]

    record = fb.get_assessment_by_id(user["uid"], assessment_id)
    if not record:
        abort(404)

    all_records = fb.get_user_assessments(user["uid"])
    target_ts = str(record.get("created_at", ""))
    records_up_to = [r for r in all_records if str(r.get("created_at", "")) <= target_ts]
    if not records_up_to:
        records_up_to = [record]
    longterm_full = analyze_longterm_stress(records_up_to)

    return render_template(
        "report.html",
        user=user,
        record=record,
        longterm=longterm_full,
        firebase_ready=fb.firebase_ready,
    )
