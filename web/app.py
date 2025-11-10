from flask import Flask, render_template, jsonify, request, session, flash, redirect, url_for
import sqlite3
import os
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

# Импортируем наши модули
from filters import ProblemFilters
from comments_manager import CommentsManager
from admin_tools import AdminTools
import sys
sys.path.append('/root/124')  # Абсолютный путь

# Импортируем blueprint вместо SalaryWebApp

from salary_system.new_blueprint import salary_new_bp


app = Flask(__name__)
app.secret_key = 'taxi-bot-secret-key-2024-change-in-production'

# Инициализация менеджеров
filters_manager = ProblemFilters()
comments_manager = CommentsManager()
admin_tools = AdminTools()

# Регистрируем blueprint

app.register_blueprint(salary_new_bp)
DB_PATH = "/root/124/shared_db/taxi_bot.db"
# Флаг для отслеживания инициализации БД
db_initialized = False


def get_db_connection():
    """Подключение к базе данных"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db():
    """Инициализация таблицы пользователей"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Создаем таблицу пользователей если её нет
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Проверяем, есть ли уже пользователи
    cursor.execute('SELECT COUNT(*) as count FROM users')
    count = cursor.fetchone()['count']

    # Создаем администратора по умолчанию если нет пользователей
    if count == 0:
        default_password = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO users (username, password_hash, full_name)
            VALUES (?, ?, ?)
        ''', ('admin', default_password, 'Администратор'))
        print("Создан пользователь по умолчанию: admin / admin123")

    conn.commit()
    conn.close()


def initialize_database():
    """Инициализация базы данных"""
    # Создаем папку для базы данных если её нет
    os.makedirs('../../../Desktop/TaxeeBotTG/shared_db', exist_ok=True)
    # Инициализируем таблицу пользователей
    init_auth_db()


def login_required(f):
    """Декоратор для проверки авторизации"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Требуется авторизация'}), 401
            else:
                return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)

    return decorated_function


def get_user_by_username(username):
    """Получить пользователя по имени"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM users WHERE username = ? AND is_active = 1', (username,))
    user = cursor.fetchone()
    conn.close()

    return user


def get_current_user():
    """Получить данные текущего пользователя"""
    if 'user_id' in session:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
        user = cursor.fetchone()
        conn.close()
        return user
    return None


# Инициализируем базу данных при запуске приложения
with app.app_context():
    initialize_database()

@app.route('/debug-routes')

def debug_routes():
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append(f"{rule.endpoint}: {rule.rule}")
    return "<br>".join(sorted(routes))


# ==================== МАРШРУТЫ АУТЕНТИФИКАЦИИ ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    # Если пользователь уже авторизован, перенаправляем на главную
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Заполните все поля', 'error')
            return render_template('login.html')

        user = get_user_by_username(username)

        if user and check_password_hash(user['password_hash'], password):
            # Сохраняем пользователя в сессии
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']

            flash(f'Добро пожаловать, {user["full_name"]}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Выход из системы"""
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('login'))


@app.route('/profile')
@login_required
def profile():
    """Профиль пользователя"""
    user = get_current_user()
    return render_template('profile.html', user=user)


# ==================== ОСНОВНЫЕ МАРШРУТЫ ====================

@app.route('/')
@login_required
def index():
    """Главная страница веб-панели"""
    user = get_current_user()
    return render_template('index.html', user=user)


@app.route('/api/stats')
@login_required
def get_stats():
    """API для получения статистики"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'актуально' THEN 1 ELSE 0 END) as active,
            SUM(CASE WHEN status = 'решено' THEN 1 ELSE 0 END) as resolved
        FROM problems
    ''')

    stats = cursor.fetchone()
    conn.close()

    return jsonify({
        'total': stats['total'],
        'active': stats['active'],
        'resolved': stats['resolved'],
        'resolved_percentage': round((stats['resolved'] / stats['total'] * 100) if stats['total'] > 0 else 0, 1)
    })


@app.route('/api/problems')
@login_required
def get_problems():
    """API для получения всех проблем с поддержкой фильтров"""
    # Проверяем, есть ли параметры фильтрации
    has_filters = any(
        key in request.args for key in ['car', 'driver', 'problem_type', 'status', 'date_from', 'date_to'])

    if has_filters:
        # Используем фильтры
        problems = filters_manager.apply_filters(request.args)

        # Конвертируем в словари
        problems_list = []
        for problem in problems:
            problems_list.append({

                'id': problem[0],
                'driver_name': problem[2],
                'car_brand': problem[3],
                'car_number': problem[4],
                'problem_type': problem[5],
                'description': problem[6],
                'status': problem[7],
                'created_at': problem[8],
                'resolved_at': problem[9]
            })

        return jsonify(problems_list)
    else:
        # Старый код для всех проблем без фильтров
        status_filter = request.args.get('status', 'all')
        conn = get_db_connection()
        cursor = conn.cursor()

        if status_filter == 'active':
            cursor.execute('SELECT * FROM problems WHERE status = "актуально" ORDER BY created_at DESC')
        elif status_filter == 'resolved':
            cursor.execute('SELECT * FROM problems WHERE status = "решено" ORDER BY created_at DESC')
        else:
            cursor.execute('SELECT * FROM problems ORDER BY created_at DESC')

        problems = cursor.fetchall()
        conn.close()

        # Конвертируем в словари
        problems_list = []
        for problem in problems:
            problems_list.append({
                'id': problem[0],
                'driver_name': problem[2],
                'car_brand': problem[3],
                'car_number': problem[4],
                'problem_type': problem[5],
                'description': problem[6],
                'status': problem[7],
                'created_at': problem[8],
                'resolved_at': problem[9]
            })

        return jsonify(problems_list)


@app.route('/api/problems/<int:problem_id>', methods=['GET'])
@login_required
def get_problem(problem_id):
    """API для получения конкретной проблемы"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM problems WHERE id = ?', (problem_id,))
    problem = cursor.fetchone()
    conn.close()

    if problem:
        return jsonify({
            'id': problem['id'],
            'driver_name': problem['driver_name'],
            'car_brand': problem['car_brand'],
            'car_number': problem['car_number'],
            'problem_type': problem['problem_type'],
            'description': problem['description'],
            'status': problem['status'],
            'created_at': problem['created_at'],
            'resolved_at': problem['resolved_at']
        })
    else:
        return jsonify({'error': 'Problem not found'}), 404


@app.route('/api/problems/<int:problem_id>/status', methods=['PUT'])
@login_required
def update_problem_status(problem_id):
    """API для обновления статуса проблемы"""
    conn = get_db_connection()
    cursor = conn.cursor()

    data = request.get_json()
    new_status = data.get('status')

    if new_status not in ['актуально', 'решено']:
        return jsonify({'error': 'Invalid status'}), 400

    resolved_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if new_status == 'решено' else None

    cursor.execute('''
        UPDATE problems 
        SET status = ?, resolved_at = ?
        WHERE id = ?
    ''', (new_status, resolved_at, problem_id))

    conn.commit()
    conn.close()

    return jsonify({'success': True, 'new_status': new_status})


@app.route('/api/problems/<int:problem_id>', methods=['DELETE'])
@login_required
def delete_problem(problem_id):
    """API для удаления проблемы"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('DELETE FROM problems WHERE id = ?', (problem_id,))
    conn.commit()
    conn.close()

    return jsonify({'success': True})


@app.route('/api/stats/by_car')
@login_required
def get_stats_by_car():
    """Статистика по автомобилям"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT 
            car_brand,
            car_number,
            COUNT(*) as total_problems,
            SUM(CASE WHEN status = 'актуально' THEN 1 ELSE 0 END) as active_problems
        FROM problems 
        GROUP BY car_brand, car_number
        ORDER BY total_problems DESC
    ''')

    stats = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in stats])


@app.route('/api/stats/by_type')
@login_required
def get_stats_by_type():
    """Статистика по типам проблем"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT 
            problem_type,
            COUNT(*) as count
        FROM problems 
        GROUP BY problem_type
        ORDER BY count DESC
    ''')

    stats = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in stats])


# ==================== API ДЛЯ ФИЛЬТРОВ ====================

@app.route('/api/filter-options')
@login_required
def get_filter_options():
    """API для получения опций фильтров"""
    options = filters_manager.get_filter_options()
    return jsonify(options)


# ==================== API ДЛЯ КОММЕНТАРИЕВ ====================

@app.route('/api/problems/<int:problem_id>/comments', methods=['GET'])
@login_required
def get_comments(problem_id):
    """API для получения комментариев заявки"""
    comments_html = comments_manager.format_comments_for_display(problem_id)
    return jsonify({'comments_html': comments_html})


@app.route('/api/problems/<int:problem_id>/comments', methods=['POST'])
@login_required
def add_comment(problem_id):
    """API для добавления комментария"""
    data = request.get_json()

    # Проверяем обязательные поля
    if not data.get('author') or not data.get('comment_text'):
        return jsonify({'error': 'Author and comment text are required'}), 400

    comment_id = comments_manager.add_comment_to_problem(
        problem_id=problem_id,
        author=data['author'],
        comment_text=data['comment_text']
    )

    return jsonify({'success': True, 'comment_id': comment_id})


@app.route('/api/comments/<int:comment_id>', methods=['DELETE'])
@login_required
def delete_comment(comment_id):
    """API для удаления комментария"""
    comments_manager.delete_comment(comment_id)
    return jsonify({'success': True})


# ==================== API ДЛЯ АДМИНИСТРИРОВАНИЯ ====================

@app.route('/api/problems/create', methods=['POST'])
@login_required
def create_problem():
    """API для создания заявки администратором"""
    data = request.get_json()

    # Проверяем обязательные поля
    required_fields = ['car_brand', 'car_number', 'problem_type', 'description']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'Field {field} is required'}), 400

    try:
        problem_id = admin_tools.create_problem_as_admin(
            car_brand=data['car_brand'],
            car_number=data['car_number'],
            problem_type=data['problem_type'],
            description=data['description'],
            driver_name=data.get('driver_name', 'Администратор')
        )

        return jsonify({'success': True, 'problem_id': problem_id})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/admin/stats')
@login_required
def get_admin_stats():
    """API для расширенной статистики"""
    try:
        stats = admin_tools.get_admin_stats()

        # Форматируем статистику для фронтенда
        formatted_stats = {
            'car_stats': [
                {'car': f"{car['car_brand']} {car['car_number']}", 'problem_count': car['problem_count']}
                for car in stats['car_stats']
            ],
            'driver_stats': [
                {'driver': driver['driver_name'], 'problem_count': driver['problem_count']}
                for driver in stats['driver_stats']
            ],
            'type_stats': [
                {'problem_type': type_stat['problem_type'], 'problem_count': type_stat['problem_count']}
                for type_stat in stats['type_stats']
            ]
        }

        return jsonify(formatted_stats)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== API ДЛЯ УПРАВЛЕНИЯ ПОЛЬЗОВАТЕЛЯМИ ====================

@app.route('/admin/users')
@login_required
def user_management():
    """Страница управления пользователями"""
    users = get_all_users()
    return render_template('user_management.html', users=users)


def get_all_users():
    """Получить всех пользователей"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT id, username, full_name, is_active, created_at 
        FROM users 
        ORDER BY created_at DESC
    ''')

    users = cursor.fetchall()
    conn.close()
    return users


def create_user(username, password, full_name):
    """Создать нового пользователя"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        password_hash = generate_password_hash(password)
        cursor.execute('''
            INSERT INTO users (username, password_hash, full_name)
            VALUES (?, ?, ?)
        ''', (username, password_hash, full_name))

        user_id = cursor.lastrowid
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        raise Exception("Пользователь с таким именем уже существует")
    finally:
        conn.close()


def update_user(user_id, username=None, full_name=None, is_active=None):
    """Обновить данные пользователя"""
    conn = get_db_connection()
    cursor = conn.cursor()

    updates = []
    params = []

    if username is not None:
        updates.append("username = ?")
        params.append(username)
    if full_name is not None:
        updates.append("full_name = ?")
        params.append(full_name)
    if is_active is not None:
        updates.append("is_active = ?")
        params.append(is_active)

    if updates:
        params.append(user_id)
        cursor.execute(f'''
            UPDATE users 
            SET {', '.join(updates)}
            WHERE id = ?
        ''', params)

        conn.commit()

    conn.close()


def change_password(user_id, new_password):
    """Изменить пароль пользователя"""
    conn = get_db_connection()
    cursor = conn.cursor()

    password_hash = generate_password_hash(new_password)
    cursor.execute('''
        UPDATE users 
        SET password_hash = ?
        WHERE id = ?
    ''', (password_hash, user_id))

    conn.commit()
    conn.close()


def delete_user(user_id):
    """Удалить пользователя"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()


@app.route('/api/admin/users', methods=['GET'])
@login_required
def api_get_users():
    """API для получения списка пользователей"""
    users = get_all_users()
    users_list = []

    for user in users:
        users_list.append({
            'id': user['id'],
            'username': user['username'],
            'full_name': user['full_name'],
            'is_active': bool(user['is_active']),
            'created_at': user['created_at']
        })

    return jsonify(users_list)


@app.route('/api/admin/users', methods=['POST'])
@login_required
def api_create_user():
    """API для создания пользователя"""
    data = request.get_json()

    try:
        required_fields = ['username', 'password', 'full_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Поле {field} обязательно'}), 400

        user_id = create_user(
            username=data['username'],
            password=data['password'],
            full_name=data['full_name']
        )

        return jsonify({'success': True, 'user_id': user_id})

    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/admin/users/<int:user_id>', methods=['PUT'])
@login_required
def api_update_user(user_id):
    """API для обновления пользователя"""
    data = request.get_json()

    try:
        update_user(
            user_id=user_id,
            username=data.get('username'),
            full_name=data.get('full_name'),
            is_active=data.get('is_active')
        )

        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/admin/users/<int:user_id>/password', methods=['PUT'])
@login_required
def api_change_password(user_id):
    """API для изменения пароля"""
    data = request.get_json()

    if not data.get('new_password'):
        return jsonify({'error': 'Новый пароль обязателен'}), 400

    try:
        change_password(user_id, data['new_password'])
        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@login_required
def api_delete_user(user_id):
    """API для удаления пользователя"""
    try:
        # Не позволяем удалить самого себя
        if user_id == session.get('user_id'):
            return jsonify({'error': 'Нельзя удалить собственный аккаунт'}), 400

        delete_user(user_id)
        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 400


# ==================== ДОПОЛНИТЕЛЬНЫЕ API ====================

@app.route('/api/problems/search')
@login_required
def search_problems():
    """API для поиска заявок по различным критериям"""
    search_query = request.args.get('q', '')

    if not search_query:
        return jsonify({'error': 'Search query is required'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    # Ищем по всем полям
    cursor.execute('''
        SELECT * FROM problems 
        WHERE 
            car_number LIKE ? OR 
            driver_name LIKE ? OR 
            problem_type LIKE ? OR 
            description LIKE ?
        ORDER BY created_at DESC
    ''', (f'%{search_query}%', f'%{search_query}%', f'%{search_query}%', f'%{search_query}%'))

    problems = cursor.fetchall()
    conn.close()

    # Конвертируем в словари
    problems_list = []
    for problem in problems:
        problems_list.append({
            'id': problem[0],
            'driver_name': problem[2],
            'car_brand': problem[3],
            'car_number': problem[4],
            'problem_type': problem[5],
            'description': problem[6],
            'status': problem[7],
            'created_at': problem[8],
            'resolved_at': problem[9]
        })

    return jsonify(problems_list)


@app.route('/api/export/problems')
@login_required
def export_problems():
    """API для экспорта заявок (например, в CSV)"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT 
            id, driver_name, car_brand, car_number, 
            problem_type, description, status, created_at, resolved_at
        FROM problems 
        ORDER BY created_at DESC
    ''')

    problems = cursor.fetchall()
    conn.close()

    # Форматируем для CSV
    csv_data = "ID,Водитель,Марка,Госномер,Тип проблемы,Описание,Статус,Создана,Решена\n"

    for problem in problems:
        csv_data += f"{problem[0]},{problem[1]},{problem[2]},{problem[3]},{problem[4]},{problem[5]},{problem[6]},{problem[7]},{problem[8] or ''}\n"

    return csv_data, 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=problems_export.csv'
    }


@app.route('/health')
def health_check():
    """API для проверки работоспособности (без авторизации)"""
    try:
        conn = get_db_connection()
        conn.close()
        return jsonify({'status': 'healthy', 'database': 'connected'})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500


# ==================== ОБРАБОТЧИКИ ОШИБОК ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


@app.errorhandler(401)
def unauthorized(error):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Authentication required'}), 401
    return redirect(url_for('login', next=request.url))


if __name__ == '__main__':
    # Запускаем приложение
    app.run(debug=True, host='0.0.0.0', port=5000)
