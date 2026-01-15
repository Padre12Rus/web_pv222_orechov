from __future__ import annotations

from flask import Blueprint, g, jsonify
from sqlalchemy import select

from auth_utils import require_auth
from database import session_scope
from models import User


user_bp = Blueprint("user", __name__)


@user_bp.route("/me", methods=["GET"])
@require_auth
def get_current_user():
    user_id = g.current_user_id

    with session_scope() as session:
        user = session.scalar(select(User).where(User.user_id == user_id))
        if not user:
            return jsonify({"error": "Пользователь не найден"}), 404

        return (
            jsonify(
                {
                    "id": user.user_id,
                    "name": user.username,
                    "phone": user.phone_number,
                    "avatar_url": None,
                }
            ),
            200,
        )
