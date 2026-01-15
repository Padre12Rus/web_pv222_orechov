from __future__ import annotations

from functools import wraps

from flask import g, jsonify, request

import auth


def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return jsonify({"error": "Отсутствует заголовок Authorization"}), 401

        parts = auth_header.split()
        if len(parts) < 2:
            return jsonify({"error": "Неверный формат заголовка Authorization"}), 401

        token = parts[1].strip()
        if not token:
            return jsonify({"error": "Отсутствует токен"}), 401

        try:
            payload = auth.verify_token(token)
        except Exception as exc:
            return jsonify({"error": str(exc)}), 401

        g.current_user_id = payload.get("user_id")
        return func(*args, **kwargs)

    return wrapper
