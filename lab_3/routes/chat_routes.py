from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import aliased

from auth_utils import require_auth
from database import session_scope
from models import Chat, ChatMember, Message, User
from routes.validation import parse_body
from schemas import CreateChatRequest, SendMessageRequest


chat_bp = Blueprint("chats", __name__)


def _fetch_chats(session, user_id: int, search=None):
    last_message_subq = (
        select(
            Message.chat_id,
            func.max(Message.created_at).label("last_message_time"),
        )
        .group_by(Message.chat_id)
        .subquery()
    )
    last_message = aliased(Message)
    other_member = aliased(ChatMember)
    other_user = aliased(User)

    stmt = (
        select(
            Chat.chat_id.label("chat_id"),
            Chat.is_group.label("is_group"),
            last_message.content.label("last_message"),
            last_message.created_at.label("last_message_time"),
            other_user.username.label("other_username"),
        )
        .join(ChatMember, ChatMember.chat_id == Chat.chat_id)
        .outerjoin(last_message_subq, last_message_subq.c.chat_id == Chat.chat_id)
        .outerjoin(
            last_message,
            and_(
                last_message.chat_id == Chat.chat_id,
                last_message.created_at == last_message_subq.c.last_message_time,
            ),
        )
        .outerjoin(
            other_member,
            and_(
                other_member.chat_id == Chat.chat_id,
                other_member.user_id != user_id,
                Chat.is_group.is_(False),
            ),
        )
        .outerjoin(other_user, other_user.user_id == other_member.user_id)
        .where(ChatMember.user_id == user_id)
        .order_by(func.coalesce(last_message.created_at, Chat.created_at).desc())
    )

    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                other_user.username.ilike(pattern),
                last_message.content.ilike(pattern),
            )
        )

    rows = session.execute(stmt).all()
    result = []
    for row in rows:
        name = "Групповой чат" if row.is_group else (row.other_username or "Неизвестный пользователь")
        result.append(
            {
                "id": row.chat_id,
                "name": name,
                "avatar_url": None,
                "last_message": row.last_message,
                "last_message_time": row.last_message_time.isoformat()
                if row.last_message_time
                else None,
            }
        )

    return result


@chat_bp.route("", methods=["GET"])
@require_auth
def get_chats():
    user_id = g.current_user_id

    with session_scope() as session:
        result = _fetch_chats(session, user_id)
        return jsonify(result), 200


@chat_bp.route("/search", methods=["GET"])
@require_auth
def search_chats():
    user_id = g.current_user_id
    query_param = request.args.get("q", "").strip()

    with session_scope() as session:
        if not query_param:
            result = _fetch_chats(session, user_id)
        else:
            result = _fetch_chats(session, user_id, search=query_param)
        return jsonify(result), 200


@chat_bp.route("/create", methods=["POST"])
@require_auth
def create_chat():
    payload, error, status = parse_body(CreateChatRequest)
    if error:
        return jsonify(error), status

    current_user_id = g.current_user_id
    if payload.user_id == current_user_id:
        return jsonify({"error": "Невозможно создать чат с самим собой"}), 400

    with session_scope() as session:
        other_user = session.scalar(
            select(User).where(User.user_id == payload.user_id)
        )
        if not other_user:
            return jsonify({"error": "Пользователь не найден"}), 404

        cm1 = aliased(ChatMember)
        cm2 = aliased(ChatMember)
        existing_chat_id = session.scalar(
            select(Chat.chat_id)
            .join(cm1, cm1.chat_id == Chat.chat_id)
            .join(cm2, cm2.chat_id == Chat.chat_id)
            .where(
                Chat.is_group.is_(False),
                cm1.user_id == current_user_id,
                cm2.user_id == payload.user_id,
            )
        )

        if existing_chat_id:
            chat_id = existing_chat_id
        else:
            chat = Chat(is_group=False)
            session.add(chat)
            session.flush()
            session.add_all(
                [
                    ChatMember(chat_id=chat.chat_id, user_id=current_user_id),
                    ChatMember(chat_id=chat.chat_id, user_id=payload.user_id),
                ]
            )
            chat_id = chat.chat_id

        return (
            jsonify(
                {
                    "id": chat_id,
                    "name": other_user.username,
                    "avatar_url": None,
                    "last_message": None,
                    "last_message_time": None,
                }
            ),
            201,
        )


@chat_bp.route("/<int:chat_id>/messages", methods=["GET"])
@require_auth
def get_messages(chat_id: int):
    user_id = g.current_user_id

    with session_scope() as session:
        membership = session.scalar(
            select(ChatMember).where(
                ChatMember.chat_id == chat_id, ChatMember.user_id == user_id
            )
        )
        if not membership:
            return jsonify({"error": "Доступ запрещен"}), 403

        messages = (
            session.execute(
                select(Message)
                .where(Message.chat_id == chat_id)
                .order_by(Message.created_at.asc())
            )
            .scalars()
            .all()
        )

        result = []
        for msg in messages:
            result.append(
                {
                    "id": msg.message_id,
                    "text": msg.content,
                    "sender_id": msg.sender_id,
                    "created_at": msg.created_at.isoformat(),
                }
            )

        return jsonify(result), 200


@chat_bp.route("/<int:chat_id>/messages", methods=["POST"])
@require_auth
def send_message(chat_id: int):
    payload, error, status = parse_body(SendMessageRequest)
    if error:
        return jsonify(error), status

    user_id = g.current_user_id

    with session_scope() as session:
        membership = session.scalar(
            select(ChatMember).where(
                ChatMember.chat_id == chat_id, ChatMember.user_id == user_id
            )
        )
        if not membership:
            return jsonify({"error": "Доступ запрещен"}), 403

        message = Message(
            chat_id=chat_id,
            sender_id=user_id,
            content=payload.text,
        )
        session.add(message)
        session.flush()
        session.refresh(message)

        return (
            jsonify(
                {
                    "id": message.message_id,
                    "text": message.content,
                    "sender_id": message.sender_id,
                    "created_at": message.created_at.isoformat(),
                }
            ),
            201,
        )
