from .auth_routes import auth_bp
from .chat_routes import chat_bp
from .contacts_routes import contacts_bp
from .user_routes import user_bp

__all__ = ["auth_bp", "chat_bp", "contacts_bp", "user_bp"]
