import sqlite3
import os


class ProblemFilters:
    def __init__(self):
        self.db_path = "/root/124/shared_db/taxi_bot.db"

    def get_db_connection(self):
        """Подключение к базе данных"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_filter_options(self):
        """Получаем опции для фильтров"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        # Уникальные машины
        cursor.execute('SELECT DISTINCT car_brand, car_number FROM problems ORDER BY car_brand, car_number')
        cars = cursor.fetchall()

        # Уникальные водители
        cursor.execute('SELECT DISTINCT driver_name FROM problems ORDER BY driver_name')
        drivers = cursor.fetchall()

        conn.close()

        return {
            'cars': [f"{car[0]} {car[1]}" for car in cars],
            'drivers': [driver[0] for driver in drivers],
            'problem_types': [
                "Двигатель", "Тормоза", "Электроника",
                "Коробка передач", "Кузов/салон", "Шины/колеса", "Другое"
            ],
            'statuses': ['актуально', 'решено']
        }

    def apply_filters(self, request_args):
        """Применяем фильтры из запроса"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM problems WHERE 1=1"
        params = []

        # Фильтр по машине - ищем и в марке и в номере
        if request_args.get('car'):
            car_filter = request_args['car']
            query += " AND (car_brand LIKE ? OR car_number LIKE ? OR (car_brand || ' ' || car_number) LIKE ?)"
            params.extend([f'%{car_filter}%', f'%{car_filter}%', f'%{car_filter}%'])

        # Фильтр по водителю
        if request_args.get('driver'):
            query += " AND driver_name LIKE ?"
            params.append(f'%{request_args["driver"]}%')

        # Фильтр по типу проблемы
        if request_args.get('problem_type'):
            query += " AND problem_type = ?"
            params.append(request_args['problem_type'])

        # Фильтр по статусу (игнорируем 'all')
        if request_args.get('status') and request_args['status'] != 'all':
            if request_args['status'] == 'active':
                query += " AND status = ?"
                params.append('актуально')
            elif request_args['status'] == 'resolved':
                query += " AND status = ?"
                params.append('решено')
            else:
                query += " AND status = ?"
                params.append(request_args['status'])

        # Фильтр по дате (от)
        if request_args.get('date_from'):
            query += " AND DATE(created_at) >= ?"
            params.append(request_args['date_from'])

        # Фильтр по дате (до)
        if request_args.get('date_to'):
            query += " AND DATE(created_at) <= ?"
            params.append(request_args['date_to'])

        query += " ORDER BY created_at DESC"

        print(f"Executing query: {query}")
        print(f"With params: {params}")

        cursor.execute(query, params)
        problems = cursor.fetchall()
        conn.close()

        return problems