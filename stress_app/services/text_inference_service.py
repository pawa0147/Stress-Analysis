from __future__ import annotations

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import numpy as np

from stress_app.services.text_features import NEG_LEX, POS_LEX, clean_text

SUBREDDIT_DISPLAY = {
    "ptsd": "PTSD & Trauma",
    "relationships": "Relationships & Interpersonal",
    "anxiety": "Anxiety & Panic",
    "domesticviolence": "Domestic Violence & Safety",
    "assistance": "Financial & Assistance",
    "survivorsofabuse": "Abuse Recovery",
    "homeless": "Housing Instability",
    "almosthomeless": "Housing Risk",
    "stress": "General Stress",
    "food_pantry": "Food & Resource Insecurity",
}


class TextInferenceService:
    """Loads Stage 2 (SAD) and Stage 3 (Dreaddit) models and executes them simultaneously."""

    def __init__(self, models_dir: str | Path) -> None:
        self.models_dir = Path(models_dir)
        self.manifest: dict[str, Any] = {}
        self.models: dict[str, Any] = {}
        self._tf = None
        self.is_ready = False
        self.load_error: str | None = None
        self._load_models()

    def _get_tf(self):
        if self._tf is None:
            import tensorflow as tf
            self._tf = tf
        return self._tf

    def _load_entry(self, key: str, entry: dict[str, Any]) -> Any:
        path = self.models_dir / entry["path"]
        if entry["type"] == "sklearn":
            return joblib.load(path)
        tf = self._get_tf()
        model = tf.keras.models.load_model(path)
        _ = model(tf.constant(["warmup sample text"]), training=False)
        return model

    def _load_models(self) -> None:
        manifest_path = self.models_dir / "model_manifest.json"
        if not manifest_path.exists():
            self.load_error = f"Missing model manifest at {manifest_path}. Run training notebooks first."
            self.is_ready = False
            return

        try:
            self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for key in ("sad_cause", "sad_severity", "dreaddit_stress", "dreaddit_category"):
                if key not in self.manifest:
                    raise KeyError(f"Manifest missing required entry: {key}")
                self.models[key] = self._load_entry(key, self.manifest[key])
            self.is_ready = True
            self.load_error = None
        except Exception as exc:
            self.is_ready = False
            self.load_error = str(exc)

    def reload(self) -> None:
        self.models.clear()
        self._load_models()

    def _predict_multiclass(
        self, key: str, raw_text: str, cleaned: str
    ) -> tuple[str, float, list[dict[str, Any]]]:
        meta = self.manifest[key]
        model = self.models[key]

        if meta["type"] == "sklearn":
            probs = model.predict_proba([raw_text])[0]
            classes = list(model.classes_)
        else:
            tf = self._get_tf()
            probs = model(tf.constant([cleaned]), training=False).numpy()[0]
            classes = list(meta["classes"])

        ranked = sorted(zip(classes, probs), key=lambda pair: float(pair[1]), reverse=True)
        top_label, top_prob = ranked[0][0], float(ranked[0][1])
        top_k = [
            {"label": str(lbl), "confidence": round(float(prob) * 100, 1)}
            for lbl, prob in ranked[:3]
        ]
        return str(top_label), round(top_prob * 100, 1), top_k

    def predict_sad(self, text: str) -> dict[str, Any]:
        """Stage 2: Predict SAD stressor cause and estimated severity."""
        start = time.perf_counter()
        if not self.is_ready:
            raise RuntimeError(self.load_error or "Models not loaded.")

        cleaned = clean_text(text)
        cause, confidence, top_causes = self._predict_multiclass("sad_cause", text, cleaned)
        sev_raw = float(self.models["sad_severity"].predict([text])[0])
        sev_clamped = round(max(0.0, min(10.0, sev_raw)), 2)

        if sev_clamped >= 6.5:
            severity_band = "High"
        elif sev_clamped >= 3.5:
            severity_band = "Moderate"
        else:
            severity_band = "Low"

        return {
            "predicted_cause": cause,
            "cause_confidence": confidence,
            "top_causes": top_causes,
            "estimated_severity": sev_clamped,
            "severity_band": severity_band,
            "model_name": self.manifest["sad_cause"]["name"],
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
        }

    def predict_dreaddit(self, text: str) -> dict[str, Any]:
        """Stage 3: Predict Dreaddit binary stress status and Reddit domain category."""
        start = time.perf_counter()
        if not self.is_ready:
            raise RuntimeError(self.load_error or "Models not loaded.")

        cleaned = clean_text(text)
        stress_meta = self.manifest["dreaddit_stress"]
        stress_model = self.models["dreaddit_stress"]

        if stress_meta["type"] == "sklearn":
            stress_prob = float(stress_model.predict_proba([text])[0][1])
        else:
            tf = self._get_tf()
            stress_prob = float(stress_model(tf.constant([cleaned]), training=False).numpy()[0][0])

        is_stressed = stress_prob >= 0.5
        raw_cat, cat_conf, top_cats = self._predict_multiclass("dreaddit_category", text, cleaned)

        formatted_top_cats = [
            {
                "label": item["label"],
                "display_name": SUBREDDIT_DISPLAY.get(item["label"], item["label"].replace("_", " ").title()),
                "confidence": item["confidence"],
            }
            for item in top_cats
        ]

        return {
            "is_stressed": is_stressed,
            "stress_status": "Stressed" if is_stressed else "Not Stressed",
            "stress_probability": round(stress_prob * 100, 1),
            "predicted_category": raw_cat,
            "category_display": SUBREDDIT_DISPLAY.get(raw_cat, raw_cat.replace("_", " ").title()),
            "category_confidence": cat_conf,
            "top_categories": formatted_top_cats,
            "stress_model_name": stress_meta["name"],
            "category_model_name": self.manifest["dreaddit_category"]["name"],
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
        }

    def predict_simultaneous(self, text: str) -> dict[str, Any]:
        """Run Stage 2 (SAD) and Stage 3 (Dreaddit) concurrently on shared user text."""
        if not text or not text.strip():
            raise ValueError("Please enter text describing how you are feeling or what is causing stress.")
        if not self.is_ready:
            raise RuntimeError(self.load_error or "Trained models are not loaded.")

        total_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=2) as pool:
            sad_future = pool.submit(self.predict_sad, text)
            dreaddit_future = pool.submit(self.predict_dreaddit, text)
            sad_result = sad_future.result()
            dreaddit_result = dreaddit_future.result()

        tokens = set(re.findall(r"[a-z]+", clean_text(text)))
        has_pos = bool(tokens & POS_LEX)
        has_neg = bool(tokens & NEG_LEX)
        stress_prob = float(dreaddit_result["stress_probability"])

        if not dreaddit_result["is_stressed"] and stress_prob < 35.0 and not has_neg:
            # Gate SAD/Dreaddit categorical labels when text clearly signals non-stressed/positive content
            scale_factor = max(0.15, stress_prob / 45.0) if has_pos else max(0.35, stress_prob / 45.0)
            adjusted_sev = round(min(float(sad_result["estimated_severity"]), float(sad_result["estimated_severity"]) * scale_factor), 2)
            sad_result["raw_predicted_cause"] = sad_result["predicted_cause"]
            sad_result["predicted_cause"] = "No Active Stressor"
            sad_result["cause_confidence"] = round(100.0 - stress_prob, 1)
            sad_result["estimated_severity"] = adjusted_sev
            sad_result["severity_band"] = "Low"
            dreaddit_result["raw_predicted_category"] = dreaddit_result["predicted_category"]
            dreaddit_result["category_display"] = "Non-Stress / Positive"
            dreaddit_result["category_confidence"] = round(100.0 - stress_prob, 1)

        return {
            "sad": sad_result,
            "dreaddit": dreaddit_result,
            "execution_mode": "concurrent_parallel",
            "total_parallel_ms": round((time.perf_counter() - total_start) * 1000, 1),
        }
