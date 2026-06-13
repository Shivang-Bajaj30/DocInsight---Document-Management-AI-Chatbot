from functools import wraps

from flask import jsonify, request

from app.config import get_settings


def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get("X-API-Key")
        settings = get_settings()
        expected = settings.api_secret_key

        if not expected or expected == "dev-secret-change-in-production":
            if api_key and api_key != expected:
                return jsonify({"detail": "Invalid API key"}), 401
            return f(*args, **kwargs)

        if not api_key or api_key != expected:
            return jsonify({"detail": "Invalid or missing API key"}), 401
        return f(*args, **kwargs)

    return decorated
