from __future__ import annotations

from typing import Any

CAUSE_GUIDANCE = {
    "Work": "Set strict boundary cutoffs for work hours, break large deliverables into time-boxed tasks, and schedule short recovery breaks between meetings.",
    "School": "Prioritize assignments using an Eisenhower matrix, use focused 25-minute study blocks, and reach out early to instructors or peers when stuck.",
    "Financial Problem": "Map fixed vs discretionary expenses over the next 30 days, separate urgent obligations from longer-term goals, and look into local financial counseling if debt feels unmanageable.",
    "Family Issues": "Identify which family conflicts require active boundaries versus calm conversation, and reserve personal decompression time outside household tension.",
    "Health, Fatigue, or Physical Pain": "Protect consistent sleep and hydration routines, pace physical exertion, and consult a healthcare professional if fatigue or pain persists.",
    "Social Relationships": "Communicate expectations clearly using 'I' statements, step back briefly from draining interactions, and lean on trusted supportive friends.",
    "Emotional Turmoil": "Use grounding exercises (such as paced breathing or journaling) to separate immediate feelings from long-term facts, and consider talking with a counselor.",
    "Everyday Decision Making": "Reduce decision fatigue by standardizing small daily routines and limiting low-stakes choices to two concrete options.",
    "No Active Stressor": "No acute stressor detected in your text reflection—maintain the healthy sleep, social, and recovery habits supporting your current state.",
    "Other": "Write down the immediate controllable actions for the next 48 hours and focus energy on one manageable step at a time.",
}


def build_final_report(
    dass: dict[str, Any],
    sad: dict[str, Any],
    dreaddit: dict[str, Any],
    longterm: dict[str, Any],
) -> dict[str, Any]:
    """Combine all 4 stages into a unified risk level, narrative summary, and guidance."""
    dass_stress_norm = min(1.0, dass["stress_score"] / 42.0)
    dass_max_norm = min(
        1.0,
        max(
            dass["stress_score"] / 42.0,
            dass["anxiety_score"] / 28.0,
            dass["depression_score"] / 34.0,
        ),
    )
    sad_sev_norm = min(1.0, float(sad.get("estimated_severity", 0.0)) / 10.0)
    dreaddit_prob_norm = min(1.0, float(dreaddit.get("stress_probability", 0.0)) / 100.0)

    stage1_points = round(42.0 * (0.65 * dass_stress_norm + 0.35 * dass_max_norm), 1)
    stage2_points = round(23.0 * sad_sev_norm, 1)
    stage3_points = round(27.0 * dreaddit_prob_norm, 1)
    stage4_adjustment = 8.0 if longterm.get("chronic_stress_flag") else 0.0

    composite = min(100.0, max(0.0, stage1_points + stage2_points + stage3_points + stage4_adjustment))
    risk_score = round(composite, 1)

    severe_dass = any(
        band in ("Severe", "Extremely Severe") for band in dass["severity"].values()
    )
    if risk_score >= 72 or (
        dass["severity"]["stress"] == "Extremely Severe" and dreaddit.get("is_stressed")
    ):
        final_risk_level = "Critical"
    elif risk_score >= 50 or severe_dass:
        final_risk_level = "High"
    elif risk_score >= 28 or dass["severity"]["stress"] == "Mild" or dreaddit.get("is_stressed"):
        final_risk_level = "Moderate"
    else:
        final_risk_level = "Low"

    recommendations: list[str] = []
    cause = sad.get("predicted_cause", "Other")
    if cause in CAUSE_GUIDANCE:
        recommendations.append(CAUSE_GUIDANCE[cause])

    domain = dreaddit.get("predicted_category", "")
    is_text_stressed = bool(dreaddit.get("is_stressed", False))
    if (is_text_stressed and domain in ("domesticviolence", "survivorsofabuse", "ptsd")) or final_risk_level in ("High", "Critical"):
        recommendations.append(
            "Your responses reflect elevated distress or safety-sensitive themes. Consider reaching out to a qualified mental health professional or a local confidential support helpline."
        )
    elif is_text_stressed and domain in ("homeless", "almosthomeless", "food_pantry", "assistance"):
        recommendations.append(
            "Consider connecting with local community assistance or social support services to ease immediate resource pressures."
        )

    if longterm.get("chronic_stress_flag"):
        recommendations.append(
            "Longitudinal history shows repeated moderate-to-high stress across recent check-ins; scheduling a structured weekly recovery routine or professional check-in is strongly recommended."
        )
    elif longterm.get("trend") == "Improving":
        recommendations.append(
            "Your stress trajectory is moving downward compared to prior sessions—continue the coping strategies that have been working for you."
        )
    elif not longterm.get("is_returning_user"):
        recommendations.append(
            "This assessment establishes your baseline. Check in again in a few days or next week to track longitudinal changes."
        )

    narrative = (
        f"Stage 1 (DASS) indicates {dass['severity']['stress']} stress (score {dass['stress_score']}/42), "
        f"{dass['severity']['anxiety']} anxiety ({dass['anxiety_score']}/42), and "
        f"{dass['severity']['depression']} depression ({dass['depression_score']}/42). "
        f"Parallel text analysis identifies '{cause}' as the primary stressor cause (Stage 2, "
        f"estimated severity {sad['estimated_severity']}/10) and classifies the text as "
        f"{dreaddit['stress_status']} within the '{dreaddit['category_display']}' domain (Stage 3)."
    )

    return {
        "final_risk_level": final_risk_level,
        "composite_risk_score": risk_score,
        "score_breakdown": {
            "stage1_dass_points": stage1_points,
            "stage1_dass_max": 42.0,
            "stage2_sad_points": stage2_points,
            "stage2_sad_max": 23.0,
            "stage3_dreaddit_points": stage3_points,
            "stage3_dreaddit_max": 27.0,
            "stage4_chronic_adjustment": stage4_adjustment,
            "stage4_chronic_max": 8.0,
        },
        "narrative_summary": narrative,
        "recommendations": recommendations,
        "disclaimer": (
            "This report is an automated ML/psychometric screening summary for self-reflection and "
            "educational insights. It is not a medical diagnosis or substitute for professional clinical care."
        ),
    }
