from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

import config


class Base(DeclarativeBase):
    pass


def _safe_decode(value) -> str:
    """Безопасное декодирование значения"""
    if value is None:
        return None
    if isinstance(value, bytes):
        try:
            return value.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return value.decode('latin-1')
            except UnicodeDecodeError:
                return value.decode('utf-8', errors='replace')
    return str(value)


def _build_db_url() -> str:
    if config.DB_URL:
        # Если используется DB_URL, убеждаемся что он правильно закодирован
        db_url = _safe_decode(config.DB_URL)
        return db_url

    # Строим URL с безопасным декодированием параметров
    # URL.create сам правильно обработает специальные символы
    username = _safe_decode(config.DB_CONFIG["user"])
    password = _safe_decode(config.DB_CONFIG["password"])
    host = _safe_decode(config.DB_CONFIG["host"])
    port = int(config.DB_CONFIG["port"])
    database = _safe_decode(config.DB_CONFIG["database"])

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    )
    return url.render_as_string(hide_password=False)


def _build_connect_args() -> dict:
    connect_args = {}
    # Устанавливаем кодировку только если она явно указана в конфиге
    # Иначе используем кодировку по умолчанию базы данных
    if config.DB_CLIENT_ENCODING:
        connect_args["client_encoding"] = config.DB_CLIENT_ENCODING
    return connect_args


engine = create_engine(
    _build_db_url(),
    pool_pre_ping=True,
    future=True,
    connect_args=_build_connect_args(),
)


@event.listens_for(engine, "connect", insert=True)
def set_encoding(dbapi_conn, connection_record):
    """Устанавливает кодировку UTF-8 после подключения"""
    try:
        with dbapi_conn.cursor() as cursor:
            encoding = config.DB_CLIENT_ENCODING or "UTF8"
            cursor.execute(f"SET client_encoding TO '{encoding}'")
    except Exception:
        # Игнорируем ошибки установки кодировки, если они возникнут
        pass
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    # Simple connectivity check to fail fast on startup.
    try:
        # Пробуем подключиться с явной установкой кодировки через SQL
        with engine.connect() as conn:
            # Устанавливаем кодировку сразу после подключения
            try:
                conn.execute(text("SET client_encoding TO 'UTF8'"))
            except Exception:
                pass  # Игнорируем ошибки установки кодировки
            conn.execute(text("SELECT 1"))
    except UnicodeDecodeError as e:
        # Специальная обработка ошибок кодировки
        error_msg = str(e)
        # Пытаемся определить, какой параметр вызывает проблему
        hint = ""
        if config.DB_URL:
            hint = " Проверьте переменную окружения DB_URL на наличие специальных символов."
        else:
            hint = " Проверьте параметры подключения (DB_PASSWORD, DB_NAME и т.д.) на наличие специальных символов."
        
        raise ConnectionError(
            f"Ошибка кодировки при подключении к базе данных.{hint} "
            f"Детали: {error_msg}"
        ) from e
    except Exception as e:
        # Перехватываем ошибку и выводим более понятное сообщение
        error_msg = str(e)
        if "codec can't decode" in error_msg or "UnicodeDecodeError" in error_msg:
            raise ConnectionError(
                f"Ошибка кодировки при подключении к базе данных. "
                f"Проверьте параметры подключения на наличие специальных символов. "
                f"Детали: {error_msg}"
            ) from e
        raise ConnectionError(f"Не удалось подключиться к базе данных: {error_msg}") from e


@contextmanager
def session_scope():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
