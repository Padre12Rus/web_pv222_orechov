import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import pool
import config

connection_pool = None


def init_db_pool():
    """
    Инициализация пула соединений с базой данных
    
    Returns:
        ThreadedConnectionPool: Пул соединений
    """
    global connection_pool
    try:
        connection_pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            host=config.DB_CONFIG['host'],
            port=config.DB_CONFIG['port'],
            database=config.DB_CONFIG['database'],
            user=config.DB_CONFIG['user'],
            password=config.DB_CONFIG['password']
        )
        return connection_pool
    except Exception as e:
        print(f"Ошибка подключения к БД: {e}")
        raise


def get_db_connection():
    """
    Получение соединения с базой данных из пула
    
    Returns:
        connection: Соединение с БД
    """
    if connection_pool is None:
        init_db_pool()
    return connection_pool.getconn()


def return_db_connection(conn):
    """
    Возврат соединения в пул
    
    Args:
        conn: Соединение с БД
    """
    if connection_pool:
        connection_pool.putconn(conn)


def execute_query(query, params=None, fetch_one=False, fetch_all=False):
    """
    Выполнение SQL запроса
    
    Args:
        query (str): SQL запрос
        params (tuple): Параметры запроса
        fetch_one (bool): Вернуть одну запись
        fetch_all (bool): Вернуть все записи
    
    Returns:
        dict или list: Результат запроса
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute(query, params)
        
        if fetch_one:
            result = cursor.fetchone()
            return dict(result) if result else None
        elif fetch_all:
            results = cursor.fetchall()
            return [dict(row) for row in results]
        else:
            conn.commit()
            return cursor.rowcount
        
    except Exception as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if conn:
            return_db_connection(conn)
