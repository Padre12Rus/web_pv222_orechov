from flask import Flask, request, jsonify
from flask_cors import CORS
from psycopg2.extras import RealDictCursor
import database
import auth
from functools import wraps
import config

app = Flask(__name__)
CORS(app)



def require_auth(f):
    """
    Декоратор для защиты endpoints, требующих авторизации
    
    Args:
        f: Функция endpoint
    
    Returns:
        function: Обернутая функция с проверкой токена
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            try:
                token = auth_header.split(' ')[1]
            except IndexError:
                return jsonify({'error': 'Неверный формат токена'}), 401
        
        if not token:
            return jsonify({'error': 'Токен не предоставлен'}), 401
        
        try:
            payload = auth.verify_token(token)
            request.current_user_id = payload['user_id']
        except Exception as e:
            return jsonify({'error': str(e)}), 401
        
        return f(*args, **kwargs)
    
    return decorated_function



@app.route('/api/auth/register', methods=['POST'])
def register():
    """
    Регистрация нового пользователя
    
    Body:
        name (str): Имя пользователя
        phone (str): Телефон пользователя
        password (str): Пароль
    
    Returns:
        JSON: {"token": "jwt_token", "user": {...}}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Нет данных'}), 400
        
        name = data.get('name')
        phone = data.get('phone')
        password = data.get('password')
        
        if not all([name, phone, password]):
            return jsonify({'error': 'Не все поля заполнены'}), 400
        
        existing_user = database.execute_query(
            "SELECT user_id FROM users WHERE phone_number = %s",
            (phone,),
            fetch_one=True
        )
        
        if existing_user:
            return jsonify({'error': 'Пользователь с таким телефоном уже существует'}), 400
        
        password_hash = auth.hash_password(password)
        
        database.execute_query(
            "INSERT INTO users (phone_number, password_hash, username) VALUES (%s, %s, %s) RETURNING user_id",
            (phone, password_hash, name)
        )
        
        user = database.execute_query(
            "SELECT user_id, username, phone_number, created_at FROM users WHERE phone_number = %s",
            (phone,),
            fetch_one=True
        )
        
        token = auth.generate_token(user['user_id'])
        
        return jsonify({
            'token': token,
            'user': {
                'id': user['user_id'],
                'name': user['username'],
                'phone': user['phone_number']
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/login', methods=['POST'])
def login():
    """
    Вход пользователя
    
    Body:
        email_or_phone (str): Телефон или email (в БД только телефон)
        password (str): Пароль
    
    Returns:
        JSON: {"token": "jwt_token", "user": {...}}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Нет данных'}), 400
        
        email_or_phone = data.get('email_or_phone')
        password = data.get('password')
        
        if not all([email_or_phone, password]):
            return jsonify({'error': 'Не все поля заполнены'}), 400
        
        user = database.execute_query(
            "SELECT user_id, username, phone_number, password_hash FROM users WHERE phone_number = %s",
            (email_or_phone,),
            fetch_one=True
        )
        
        if not user:
            return jsonify({'error': 'Неверный телефон или пароль'}), 401
        
        if not auth.verify_password(password, user['password_hash']):
            return jsonify({'error': 'Неверный телефон или пароль'}), 401
        
        token = auth.generate_token(user['user_id'])
        
        return jsonify({
            'token': token,
            'user': {
                'id': user['user_id'],
                'name': user['username'],
                'phone': user['phone_number']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/logout', methods=['POST'])
@require_auth
def logout():
    """
    Выход из системы (на клиенте просто удаляется токен)
    
    Returns:
        JSON: {"message": "Успешный выход"}
    """
    return jsonify({'message': 'Успешный выход'}), 200



@app.route('/api/user/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Получение информации о текущем пользователе
    
    Returns:
        JSON: {"id": 1, "name": "...", "phone": "...", "avatar_url": "..."}
    """
    try:
        user_id = request.current_user_id
        
        user = database.execute_query(
            "SELECT user_id, username, phone_number FROM users WHERE user_id = %s",
            (user_id,),
            fetch_one=True
        )
        
        if not user:
            return jsonify({'error': 'Пользователь не найден'}), 404
        
        return jsonify({
            'id': user['user_id'],
            'name': user['username'],
            'phone': user['phone_number'],
            'avatar_url': None
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/chats', methods=['GET'])
@require_auth
def get_chats():
    """
    Получение списка чатов текущего пользователя
    
    Returns:
        JSON: [{"id": 1, "name": "...", "avatar_url": "...", "last_message": "...", "last_message_time": "..."}, ...]
    """
    try:
        user_id = request.current_user_id
        
        query = """
            SELECT DISTINCT 
                c.chat_id as id,
                CASE 
                    WHEN c.is_group THEN 'Групповой чат'
                    ELSE COALESCE(other_user.username, 'Неизвестный пользователь')
                END as name,
                NULL as avatar_url,
                m.content as last_message,
                m.created_at as last_message_time,
                COALESCE(m.created_at, c.created_at) as sort_time
            FROM chats c
            INNER JOIN chat_members cm ON c.chat_id = cm.chat_id
            LEFT JOIN messages m ON c.chat_id = m.chat_id 
                AND m.message_id = (
                    SELECT message_id FROM messages 
                    WHERE chat_id = c.chat_id 
                    ORDER BY created_at DESC LIMIT 1
                )
            LEFT JOIN chat_members other_cm ON c.chat_id = other_cm.chat_id AND other_cm.user_id != %s
            LEFT JOIN users other_user ON other_cm.user_id = other_user.user_id
            WHERE cm.user_id = %s
            ORDER BY sort_time DESC
        """
        
        chats = database.execute_query(query, (user_id, user_id), fetch_all=True)
        
        result = []
        for chat in chats:
            result.append({
                'id': chat['id'],
                'name': chat['name'],
                'avatar_url': chat['avatar_url'],
                'last_message': chat['last_message'],
                'last_message_time': chat['last_message_time'].isoformat() if chat['last_message_time'] else None
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/chats/search', methods=['GET'])
@require_auth
def search_chats():
    """
    Поиск чатов
    
    Query params:
        q (str): Поисковый запрос
    
    Returns:
        JSON: [{"id": 1, "name": "...", ...}, ...]
    """
    try:
        user_id = request.current_user_id
        query_param = request.args.get('q', '')
        
        if not query_param:
            return get_chats()
        
        search_query = """
            SELECT DISTINCT 
                c.chat_id as id,
                CASE 
                    WHEN c.is_group THEN 'Групповой чат'
                    ELSE COALESCE(other_user.username, 'Неизвестный пользователь')
                END as name,
                NULL as avatar_url,
                m.content as last_message,
                m.created_at as last_message_time,
                COALESCE(m.created_at, c.created_at) as sort_time
            FROM chats c
            INNER JOIN chat_members cm ON c.chat_id = cm.chat_id
            LEFT JOIN chat_members other_cm ON c.chat_id = other_cm.chat_id AND other_cm.user_id != %s
            LEFT JOIN users other_user ON other_cm.user_id = other_user.user_id
            LEFT JOIN messages m ON c.chat_id = m.chat_id 
                AND m.message_id = (
                    SELECT message_id FROM messages 
                    WHERE chat_id = c.chat_id 
                    ORDER BY created_at DESC LIMIT 1
                )
            WHERE cm.user_id = %s 
                AND (other_user.username ILIKE %s OR m.content ILIKE %s)
            ORDER BY sort_time DESC
        """
        
        search_pattern = f'%{query_param}%'
        chats = database.execute_query(
            search_query,
            (user_id, user_id, search_pattern, search_pattern),
            fetch_all=True
        )
        
        result = []
        for chat in chats:
            result.append({
                'id': chat['id'],
                'name': chat['name'],
                'avatar_url': chat['avatar_url'],
                'last_message': chat['last_message'],
                'last_message_time': chat['last_message_time'].isoformat() if chat['last_message_time'] else None
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/contacts', methods=['GET'])
@require_auth
def get_contacts():
    """
    Получение списка всех пользователей (кроме текущего)
    
    Returns:
        JSON: [{"id": 1, "name": "...", "phone": "..."}, ...]
    """
    try:
        user_id = request.current_user_id
        
        users = database.execute_query(
            """
            SELECT user_id, username, phone_number 
            FROM users 
            WHERE user_id != %s
            ORDER BY username
            """,
            (user_id,),
            fetch_all=True
        )
        
        result = []
        for user in users:
            result.append({
                'id': user['user_id'],
                'name': user['username'],
                'phone': user['phone_number'],
                'avatar_url': None
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/chats/create', methods=['POST'])
@require_auth
def create_chat():
    """
    Создание нового чата с пользователем
    
    Body:
        user_id (int): ID пользователя для создания чата
    
    Returns:
        JSON: {"id": 1, "name": "...", ...} - данные созданного чата
    """
    try:
        current_user_id = request.current_user_id
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Нет данных'}), 400
        
        other_user_id = data.get('user_id')
        
        if not other_user_id:
            return jsonify({'error': 'Не указан user_id'}), 400
        
        if other_user_id == current_user_id:
            return jsonify({'error': 'Нельзя создать чат с самим собой'}), 400
        
        other_user = database.execute_query(
            "SELECT user_id, username FROM users WHERE user_id = %s",
            (other_user_id,),
            fetch_one=True
        )
        
        if not other_user:
            return jsonify({'error': 'Пользователь не найден'}), 404
        
        existing_chat = database.execute_query(
            """
            SELECT c.chat_id 
            FROM chats c
            INNER JOIN chat_members cm1 ON c.chat_id = cm1.chat_id AND cm1.user_id = %s
            INNER JOIN chat_members cm2 ON c.chat_id = cm2.chat_id AND cm2.user_id = %s
            WHERE c.is_group = FALSE
            """,
            (current_user_id, other_user_id),
            fetch_one=True
        )
        
        if existing_chat:
            chat_id = existing_chat['chat_id']
        else:
            from psycopg2.extras import RealDictCursor
            conn = database.get_db_connection()
            try:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
                cursor.execute(
                    "INSERT INTO chats (is_group) VALUES (FALSE) RETURNING chat_id",
                )
                chat_id = cursor.fetchone()['chat_id']
                
                cursor.execute(
                    "INSERT INTO chat_members (chat_id, user_id) VALUES (%s, %s)",
                    (chat_id, current_user_id)
                )
                cursor.execute(
                    "INSERT INTO chat_members (chat_id, user_id) VALUES (%s, %s)",
                    (chat_id, other_user_id)
                )
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise e
            finally:
                database.return_db_connection(conn)
        
        return jsonify({
            'id': chat_id,
            'name': other_user['username'],
            'avatar_url': None,
            'last_message': None,
            'last_message_time': None
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/chats/<int:chat_id>/messages', methods=['GET'])
@require_auth
def get_messages(chat_id):
    """
    Получение сообщений в чате
    
    Args:
        chat_id (int): ID чата
    
    Returns:
        JSON: [{"id": 1, "text": "...", "sender_id": 2, "created_at": "..."}, ...]
    """
    try:
        user_id = request.current_user_id
        
        membership = database.execute_query(
            "SELECT * FROM chat_members WHERE chat_id = %s AND user_id = %s",
            (chat_id, user_id),
            fetch_one=True
        )
        
        if not membership:
            return jsonify({'error': 'Доступ запрещен'}), 403
        
        messages = database.execute_query(
            """
            SELECT message_id, sender_id, content, created_at 
            FROM messages 
            WHERE chat_id = %s 
            ORDER BY created_at ASC
            """,
            (chat_id,),
            fetch_all=True
        )
        
        result = []
        for msg in messages:
            result.append({
                'id': msg['message_id'],
                'text': msg['content'],
                'sender_id': msg['sender_id'],
                'created_at': msg['created_at'].isoformat()
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/chats/<int:chat_id>/messages', methods=['POST'])
@require_auth
def send_message(chat_id):
    """
    Отправка сообщения в чат
    
    Args:
        chat_id (int): ID чата
    
    Body:
        text (str): Текст сообщения
    
    Returns:
        JSON: {"id": 1, "text": "...", "sender_id": 2, "created_at": "..."}
    """
    try:
        user_id = request.current_user_id
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Нет данных'}), 400
        
        text = data.get('text')
        
        if not text:
            return jsonify({'error': 'Текст сообщения не может быть пустым'}), 400
        
        membership = database.execute_query(
            "SELECT * FROM chat_members WHERE chat_id = %s AND user_id = %s",
            (chat_id, user_id),
            fetch_one=True
        )
        
        if not membership:
            return jsonify({'error': 'Доступ запрещен'}), 403
        
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(
                "INSERT INTO messages (chat_id, sender_id, content) VALUES (%s, %s, %s) RETURNING message_id, sender_id, content, created_at",
                (chat_id, user_id, text)
            )
            message = dict(cursor.fetchone())
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            database.return_db_connection(conn)
        
        return jsonify({
            'id': message['message_id'],
            'text': message['content'],
            'sender_id': message['sender_id'],
            'created_at': message['created_at'].isoformat()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500



if __name__ == '__main__':
    try:
        database.init_db_pool()
        print("Подключение к базе данных установлено")
    except Exception as e:
        print(f"Ошибка подключения к БД: {e}")
        exit(1)
    
    print(f"Сервер запущен на http://{config.SERVER_HOST}:{config.SERVER_PORT}")
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.DEBUG)
