import os
from dotenv import load_dotenv

load_dotenv()


def _safe_getenv(key: str, default: str = None) -> str:
    """Безопасное получение переменной окружения с обработкой кодировки"""
    try:
        value = os.getenv(key, default)
        if value is None:
            return None
        # Если значение уже строка, возвращаем как есть
        if isinstance(value, str):
            return value
        # Если это bytes, пытаемся декодировать
        if isinstance(value, bytes):
            try:
                return value.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    # Пытаемся декодировать как latin-1, если UTF-8 не работает
                    return value.decode('latin-1')
                except UnicodeDecodeError:
                    # В крайнем случае используем replace для замены проблемных символов
                    return value.decode('utf-8', errors='replace')
        return str(value)
    except Exception as e:
        # В случае любой ошибки возвращаем значение по умолчанию
        print(f"Предупреждение: ошибка при чтении переменной окружения {key}: {e}")
        return default


DB_CONFIG = {
    'host': _safe_getenv('DB_HOST', 'localhost'),
    'port': _safe_getenv('DB_PORT', '5432'),
    'database': _safe_getenv('DB_NAME', 'messenger_db'),
    'user': _safe_getenv('DB_USER', 'postgres'),
    'password': _safe_getenv('DB_PASSWORD', 'postgres')
}
DB_URL = _safe_getenv('DB_URL')
DB_CLIENT_ENCODING = _safe_getenv('DB_CLIENT_ENCODING') or _safe_getenv('PGCLIENTENCODING')

JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24 * 7

SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
SERVER_PORT = int(os.getenv('SERVER_PORT', '8000'))
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
