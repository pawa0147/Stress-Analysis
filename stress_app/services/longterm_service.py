from __future__ import annotations

from collections import Counter
from typing import Any


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def analyze_longterm_stress(
    past_assessments: list[dict[str, Any]],
    current_assessment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute Stage 4 longitudinal stress trends and recurring triggers for returning users."""
    combined = list(past_assessments or [])
    if current_assessment is not None:
        combined.append(current_assessment)

    combined.sort(key=lambda r: str(r.get("created_at", "")))
    total_visits = len(combined)

    if total_visits == 0:
        return {
            "is_returning_user": False,
            "visit_number": 0,
            "trend": "No Data",
            "chronic_stress_flag": False,
            "rolling_avg_stress": 0.0,
            "stress_delta_prev": 0,
            "stress_delta_baseline": 0,
            "recurring_causes": [],
            "recurring_domains": [],
            "timeline": [],
            "summary_text": "No assessment records found yet.",
        }

    timeline: list[dict[str, Any]] = []
    stress_scores: list[int] = []
    depression_scores: list[int] = []
    anxiety_scores: list[int] = []
    causes: list[str] = []
    domains: list[str] = []
    high_stress_sessions = 0

    for idx, rec in enumerate(combined, start=1):
        dass = rec.get("dass", {})
        sad = rec.get("sad", {})
        dreaddit = rec.get("dreaddit", {})

        s_score = int(dass.get("stress_score", 0))
        d_score = int(dass.get("depression_score", 0))
        a_score = int(dass.get("anxiety_score", 0))
        cause = sad.get("predicted_cause") or "Unknown"
        domain = dreaddit.get("predicted_category") or "Unknown"
        is_stressed_text = bool(dreaddit.get("is_stressed", False))

        stress_scores.append(s_score)
        depression_scores.append(d_score)
        anxiety_scores.append(a_score)
        if cause != "Unknown":
            causes.append(cause)
        if domain != "Unknown":
            domains.append(domain)

        if s_score >= 19 or (s_score >= 15 and is_stressed_text):
            high_stress_sessions += 1

        raw_date = str(rec.get("created_at", ""))
        short_date = raw_date[:10] if len(raw_date) >= 10 else f"Visit {idx}"
        timeline.append(
            {
                "visit": idx,
                "date": raw_date,
                "label": f"#{idx} ({short_date})",
                "stress_score": s_score,
                "depression_score": d_score,
                "anxiety_score": a_score,
                "sad_cause": cause,
                "sad_severity": round(_safe_float(sad.get("estimated_severity", 0.0)), 2),
                "dreaddit_stressed": is_stressed_text,
                "dreaddit_category": domain,
                "final_risk_level": rec.get("final_risk_level", "Moderate"),
            }
        )

    is_returning = total_visits >= 2
    latest_stress = stress_scores[-1]
    baseline_stress = stress_scores[0]
    recent_window = stress_scores[-5:]
    rolling_avg = round(sum(recent_window) / len(recent_window), 2)

    if not is_returning:
        trend = "Baseline Recorded"
        delta_prev = 0
        delta_baseline = 0
        chronic_flag = False
        summary = (
            "First session recorded as your baseline. Complete future check-ins to unlock "
            "longitudinal stress trajectories, delta comparisons, and recurring cause tracking."
        )
    else:
        prev_stress = stress_scores[-2]
        delta_prev = latest_stress - prev_stress
        delta_baseline = latest_stress - baseline_stress

        prior_recent = stress_scores[:-1][-3:]
        prior_avg = sum(prior_recent) / len(prior_recent)
        diff_from_prior = latest_stress - prior_avg

        if diff_from_prior >= 4 or delta_prev >= 6:
            trend = "Worsening"
        elif diff_from_prior <= -4 or delta_prev <= -6:
            trend = "Improving"
        else:
            trend = "Stable"

        recent_3_high = sum(1 for val in stress_scores[-3:] if val >= 19)
        chronic_flag = recent_3_high >= 2 or (total_visits >= 3 and high_stress_sessions / total_visits >= 0.5)

        direction_phrase = {
            "Worsening": "an upward (worsening) stress trend",
            "Improving": "a downward (improving) stress trend",
            "Stable": "a relatively stable stress pattern",
        }[trend]
        sign = "+" if delta_prev > 0 else ""
        summary = (
            f"Check-in #{total_visits}: DASS Stress is {latest_stress} ({sign}{delta_prev} vs previous check-in), "
            f"indicating {direction_phrase} with a recent average of {rolling_avg}."
        )
        if chronic_flag:
            summary += " Elevated stress persisted across multiple check-ins, indicating chronic stress risk."

    cause_counts = Counter(causes).most_common(5)
    recurring_causes = [
        {"name": name, "count": cnt, "percentage": round((cnt / total_visits) * 100, 1)}
        for name, cnt in cause_counts
    ]

    domain_counts = Counter(domains).most_common(5)
    recurring_domains = [
        {"name": name, "count": cnt, "percentage": round((cnt / total_visits) * 100, 1)}
        for name, cnt in domain_counts
    ]

    if is_returning and recurring_causes:
        top_cause = recurring_causes[0]
        summary += f" Most frequent stressor cause: {top_cause['name']} ({top_cause['count']}/{total_visits} sessions)."

    return {
        "is_returning_user": is_returning,
        "visit_number": total_visits,
        "baseline_stress": baseline_stress,
        "latest_stress": latest_stress,
        "previous_stress": stress_scores[-2] if is_returning else None,
        "stress_delta_prev": delta_prev,
        "stress_delta_baseline": delta_baseline,
        "rolling_avg_stress": rolling_avg,
        "overall_avg_stress": round(sum(stress_scores) / total_visits, 2),
        "overall_avg_depression": round(sum(depression_scores) / total_visits, 2),
        "overall_avg_anxiety": round(sum(anxiety_scores) / total_visits, 2),
        "trend": trend,
        "chronic_stress_flag": chronic_flag,
        "high_stress_sessions": high_stress_sessions,
        "recurring_causes": recurring_causes,
        "recurring_domains": recurring_domains,
        "timeline": timeline,
        "summary_text": summary,
    }
