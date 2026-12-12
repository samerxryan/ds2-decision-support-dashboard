"""Fabrique de l'application Flask et configuration transverse."""
import os
import secrets

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import db, migrate
from .utils.errors import ApiError

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
PAGES = {"index", "login", "dashboard", "projects", "project", "admin"}


def create_app(config_object=None):
    app = Flask(
        __name__,
        static_folder=os.path.join(FRONTEND_DIR, "assets"),
        static_url_path="/assets",
    )
    app.config.from_object(config_object or Config)

    if not app.config.get("SECRET_KEY"):
        # Secret éphémère en développement : les sessions sont invalidées au redémarrage.
        app.config["SECRET_KEY"] = secrets.token_urlsafe(48)
        app.logger.warning(
            "SECRET_KEY absente de l'environnement : un secret éphémère a été généré."
        )

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401  (enregistrement des modèles)
    from .routes.api import api_bp

    app.register_blueprint(api_bp, url_prefix="/api/v1")

    _register_page_routes(app)
    _register_error_handlers(app)
    _register_security_headers(app)
    _register_cli(app)
    return app


def _register_page_routes(app):
    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<page>")
    def page(page):
        if page not in PAGES:
            return send_from_directory(FRONTEND_DIR, "index.html"), 404
        return send_from_directory(FRONTEND_DIR, f"{page}.html")

    @app.get("/favicon.ico")
    def favicon():
        return send_from_directory(os.path.join(FRONTEND_DIR, "assets"), "favicon.svg")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})


def _register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify(error.to_dict()), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        if request.path.startswith("/api/"):
            code = {
                400: "BAD_REQUEST",
                401: "UNAUTHORIZED",
                403: "FORBIDDEN",
                404: "NOT_FOUND",
                405: "METHOD_NOT_ALLOWED",
                413: "PAYLOAD_TOO_LARGE",
            }.get(error.code, "HTTP_ERROR")
            return jsonify({"error": {"code": code, "message": error.description}}), error.code
        return error

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        app.logger.exception("Erreur interne non gérée")
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "INTERNAL_ERROR",
                            "message": "Une erreur interne est survenue.",
                        }
                    }
                ),
                500,
            )
        return "Erreur interne", 500


def _register_security_headers(app):
    @app.after_request
    def set_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
        if request.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


def _register_cli(app):
    from .seed import seed_database

    @app.cli.command("seed")
    def seed_command():
        """Charge le jeu de données de démonstration (réexécutable)."""
        seed_database()
        print("Jeu de données de démonstration chargé.")
