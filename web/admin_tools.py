import sqlite3
import os
from datetime import datetime


class AdminTools:
    def __init__(self):
        self.db_path = "/root/124/shared_db/taxi_bot.db"

    def get_db_connection(self):
        """Подключение к базе данных"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_problem_as_admin(self, car_brand, car_number, problem_type, description, driver_name="Администратор"):
        """Создание заявки администратором"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO problems 
            (driver_id, driver_name, car_brand, car_number, problem_type, description)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (0, driver_name, car_brand, car_number, problem_type, description))

        conn.commit()
        problem_id = cursor.lastrowid
        conn.close()
        return problem_id

    def get_admin_stats(self):
        """Расширенная статистика для админа"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        # Статистика по машинам
        cursor.execute('''
            SELECT car_brand, car_number, COUNT(*) as problem_count
            FROM problems 
            GROUP BY car_brand, car_number 
            ORDER BY problem_count DESC
        ''')
        car_stats = [dict(row) for row in cursor.fetchall()]

        # Статистика по водителям
        cursor.execute('''
            SELECT driver_name, COUNT(*) as problem_count
            FROM problems 
            GROUP BY driver_name 
            ORDER BY problem_count DESC
        ''')
        driver_stats = [dict(row) for row in cursor.fetchall()]

        # Статистика по типам проблем
        cursor.execute('''
            SELECT problem_type, COUNT(*) as problem_count
            FROM problems 
            GROUP BY problem_type 
            ORDER BY problem_count DESC
        ''')
        type_stats = [dict(row) for row in cursor.fetchall()]

        conn.close()

        return {
            'car_stats': car_stats,
            'driver_stats': driver_stats,
            'type_stats': type_stats
        }