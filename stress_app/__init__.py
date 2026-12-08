from __future__ import annotations

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from stress_app.config import Config
from stress_app.services.firebase_service import FirebaseService
from stress_app.services.text_inference_service import TextInferenceService


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    cfg = type("AppConfig", (), app.config)
    app.extensions["firebase_service"] = FirebaseService(cfg)
    app.extensions["text_service"] = TextInferenceService(app.config["SAVED_MODELS_DIR"])

    from stress_app.routes.assessment_routes import assessment_bp
    from stress_app.routes.auth_routes import auth_bp
    from stress_app.routes.history_routes import history_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(assessment_bp)
    app.register_blueprint(history_bp)

    def _render_error(status_code: int, title: str, message: str):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": message}), status_code
        return (
            render_template(
                "error.html",
                status_code=status_code,
                error_title=title,
                error_message=message,
            ),
            status_code,
        )

    @app.errorhandler(404)
    def handle_404(_err):
        return _render_error(
            404,
            "Page not found",
            "The page you requested does not exist or may have been moved.",
        )

    @app.errorhandler(403)
    def handle_403(_err):
        return _render_error(
            403,
            "Access denied",
            "You do not have permission to view this page.",
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        if isinstance(err, HTTPException):
            return _render_error(
                err.code or 500,
                err.name or "Request error",
                err.description or "Unable to process this request.",
            )
        app.logger.exception("Unhandled application error: %s", err)
        return _render_error(
            500,
            "Something went wrong",
            "We ran into an unexpected problem while loading this page. Please try again.",
        )

    return app
