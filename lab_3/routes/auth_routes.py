from __future__ import annotations

from flask import Blueprint, jsonify
from sqlalchemy import select

import auth
from auth_utils import require_auth
from database import session_scope
from models import User
from schemas import LoginRequest, RegisterRequest
from routes.validation import parse_body


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    payload, error, status = parse_body(RegisterRequest)
    if error:
        return jsonify(error), status

    with session_scope() as session:
        existing_user = session.scalar(
            select(User).where(User.phone_number == payload.phone)
        )
        if existing_user:
            return jsonify({"error": "Пользователь уже существует"}), 400

        user = User(
            username=payload.name,
            phone_number=payload.phone,
            password_hash=auth.hash_password(payload.password),
        )
        session.add(user)
        session.flush()

        token = auth.generate_token(user.user_id)
        return (
            jsonify(
                {
                    "token": token,
                    "user": {
                        "id": user.user_id,
                        "name": user.username,
                        "phone": user.phone_number,
                    },
                }
            ),
            201,
        )


@auth_bp.route("/login", methods=["POST"])
def login():
    payload, error, status = parse_body(LoginRequest)
    if error:
        return jsonify(error), status

    with session_scope() as session:
        user = session.scalar(
            select(User).where(User.phone_number == payload.email_or_phone)
        )
        if not user:
            return jsonify({"error": "Неверные учетные данные"}), 401

        if not auth.verify_password(payload.password, user.password_hash):
            return jsonify({"error": "Неверные учетные данные"}), 401

        token = auth.generate_token(user.user_id)
        return (
            jsonify(
                {
                    "token": token,
                    "user": {
                        "id": user.user_id,
                        "name": user.username,
                        "phone": user.phone_number,
                    },
                }
            ),
            200,
        )


@auth_bp.route("/logout", methods=["POST"])
@require_auth
def logout():
    return jsonify({"message": "Выход выполнен успешно"}), 200
