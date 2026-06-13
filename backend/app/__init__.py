from flask import Flask, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException

from app.config import get_settings
from app.db.database import init_db
from app.routes.chat import bp as chat_bp
from app.routes.documents import bp as documents_bp
from app.routes.pages import bp as pages_bp
from app.routes.system import bp as system_bp
from app.security.middleware import register_security_headers
from app.services.seed import seed_sample_documents


def create_app() -> Flask:
    settings = get_settings()

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = settings.max_upload_size_mb * 1024 * 1024

    CORS(
        app,
        origins=settings.cors_origin_list,
        supports_credentials=True,
        methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    limiter = Limiter(get_remote_address, app=app, default_limits=["200 per minute"])

    register_security_headers(app)

    app.register_blueprint(system_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(chat_bp)

    @app.get("/")
    def root():
        return jsonify({"service": "DocInsight API", "framework": "Flask"})

    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        return jsonify({"detail": e.description or e.name}), e.code

    @app.errorhandler(413)
    def handle_too_large(e):
        return jsonify({"detail": f"File exceeds {settings.max_upload_size_mb}MB limit"}), 413

    with app.app_context():
        init_db()
        seed_sample_documents()

    return app
