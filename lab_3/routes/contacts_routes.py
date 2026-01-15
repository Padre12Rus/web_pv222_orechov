from __future__ import annotations

from flask import Blueprint, g, jsonify
from sqlalchemy import select

from auth_utils import require_auth
from database import session_scope
from models import User


contacts_bp = Blueprint("contacts", __name__)


@contacts_bp.route("", methods=["GET"])
@require_auth
def get_contacts():
    user_id = g.current_user_id

    with session_scope() as session:
        users = (
            session.execute(
                select(User)
                .where(User.user_id != user_id)
                .order_by(User.username)
            )
            .scalars()
            .all()
        )

        result = []
        for user in users:
            result.append(
                {
                    "id": user.user_id,
                    "name": user.username,
                    "phone": user.phone_number,
                    "avatar_url": None,
                }
            )

        return jsonify(result), 200
