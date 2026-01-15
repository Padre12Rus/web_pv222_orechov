from __future__ import annotations

from pathlib import Path

from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_swagger_ui import get_swaggerui_blueprint

import config
from database import init_db
from routes import auth_bp, chat_bp, contacts_bp, user_bp

BASE_DIR = Path(__file__).resolve().parent


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(user_bp, url_prefix="/api/user")
    app.register_blueprint(chat_bp, url_prefix="/api/chats")
    app.register_blueprint(contacts_bp, url_prefix="/api/contacts")

    swaggerui_blueprint = get_swaggerui_blueprint(
        "/docs",
        "/openapi.json",
        config={"app_name": "API Мессенджера"},
    )
    app.register_blueprint(swaggerui_blueprint, url_prefix="/docs")

    @app.get("/openapi.json")
    def openapi_spec():
        return send_from_directory(BASE_DIR, "openapi.json")

    return app


app = create_app()


if __name__ == "__main__":
    try:
        init_db()
    except Exception as exc:
        print(f"Ошибка подключения к базе данных: {exc}")
        raise SystemExit(1)

    print(f"Сервер запущен на http://{config.SERVER_HOST}:{config.SERVER_PORT}")
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.DEBUG)
