from __future__ import annotations

from flask import Flask

from app.config import Config
from app.services.firebase_service import FirebaseService
from app.services.text_inference_service import TextInferenceService


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    cfg = type("AppConfig", (), app.config)
    app.extensions["firebase_service"] = FirebaseService(cfg)
    app.extensions["text_service"] = TextInferenceService(app.config["SAVED_MODELS_DIR"])

    from app.routes.assessment_routes import assessment_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.history_routes import history_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(assessment_bp)
    app.register_blueprint(history_bp)

    return app
