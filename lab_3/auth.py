import jwt
import bcrypt
from datetime import datetime, timedelta
import config


def hash_password(password: str) -> str:
    """
    Хэширование пароля
    
    Args:
        password (str): Пароль в открытом виде
    
    Returns:
        str: Хэшированный пароль
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """
    Проверка пароля
    
    Args:
        password (str): Пароль в открытом виде
        hashed (str): Хэшированный пароль
    
    Returns:
        bool: True если пароль верный
    """
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def generate_token(user_id: int) -> str:
    """
    Генерация JWT токена
    
    Args:
        user_id (int): ID пользователя
    
    Returns:
        str: JWT токен
    """
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=config.JWT_EXPIRATION_HOURS),
        'iat': datetime.utcnow()
    }
    token = jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)
    return token


def verify_token(token: str) -> dict:
    """
    Проверка и декодирование JWT токена
    
    Args:
        token (str): JWT токен
    
    Returns:
        dict: Пayload токена (содержит user_id)
    
    Raises:
        jwt.ExpiredSignatureError: Токен истек
        jwt.InvalidTokenError: Невалидный токен
    """
    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception('Токен истек')
    except jwt.InvalidTokenError:
        raise Exception('Невалидный токен')
