import sqlite3
from datetime import datetime, time
from typing import List, Optional
import os
from .models import DriverShift, FuelRefill


class SalaryDatabase:
    def __init__(self, db_name=None):
        if db_name is None:
            # Автоматически определяем путь к БД относительно расположения файла
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.db_name = os.path.join(base_dir, "shared_db", "taxi_bot.db")
        else:
            self.db_name = db_name

        print(f"📊 Используем базу данных: {self.db_name}")
        self.init_db()

    def init_db(self):  # ← ЭТА ФУНКЦИЯ ДОЛЖНА БЫТЬ С ОТСТУПОМ
        """Создаем таблицы для учета смен"""
        # Проверяем существование директории
        os.makedirs(os.path.dirname(self.db_name), exist_ok=True)

        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        # ... остальной код init_db ...

        # Таблица смен водителей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS driver_shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                driver_name TEXT NOT NULL,
                car_number TEXT NOT NULL,
                shift_date DATE NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                start_mileage INTEGER NOT NULL,
                end_mileage INTEGER NOT NULL,
                total_income REAL NOT NULL,
                cash_income REAL NOT NULL,
                card_income REAL NOT NULL,
                total_fuel_cost REAL NOT NULL,
                driver_income REAL NOT NULL,
                company_income REAL NOT NULL,
                driver_cash_payment REAL NOT NULL,
                driver_card_payment REAL NOT NULL,
                final_settlement REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица заправок
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fuel_refills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shift_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                refill_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (shift_id) REFERENCES driver_shifts (id) ON DELETE CASCADE
            )
        ''')

        # Проверяем, создались ли таблицы
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('driver_shifts', 'fuel_refills')")
        tables = cursor.fetchall()
        print(f"✅ Созданы таблицы: {[table[0] for table in tables]}")

        conn.commit()
        conn.close()

    def add_driver_shift(self, shift: DriverShift) -> int:
        """Добавляем смену водителя в базу"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        # Расчеты по схеме 50/50
        total_fuel_cost = sum(fuel.amount for fuel in shift.fuel_refills)
        net_income = shift.total_income - total_fuel_cost
        driver_income = net_income * 0.5
        company_income = net_income * 0.5

        # Расчет окончательных выплат
        driver_cash_payment = shift.cash_income * 0.5
        driver_card_payment = shift.card_income * 0.5

        # Итоговый расчет с водителем
        if shift.cash_income >= driver_income:
            final_settlement = shift.cash_income - driver_income
        else:
            final_settlement = shift.cash_income - driver_income  # отрицательное = доплата водителю

        cursor.execute('''
            INSERT INTO driver_shifts 
            (driver_name, car_number, shift_date, start_time, end_time, 
             start_mileage, end_mileage, total_income, cash_income, card_income,
             total_fuel_cost, driver_income, company_income, 
             driver_cash_payment, driver_card_payment, final_settlement)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            shift.driver_name, shift.car_number, shift.shift_date,
            shift.start_time.strftime('%H:%M:%S'), shift.end_time.strftime('%H:%M:%S'),  # ← ИСПРАВЛЕНО
            shift.start_mileage, shift.end_mileage, shift.total_income, shift.cash_income,
            shift.card_income, total_fuel_cost, driver_income,
            company_income, driver_cash_payment, driver_card_payment,
            final_settlement
        ))

        shift_id = cursor.lastrowid

        # Сохраняем заправки
        for fuel in shift.fuel_refills:
            cursor.execute('''
                INSERT INTO fuel_refills (shift_id, amount, refill_time)
                VALUES (?, ?, ?)
            ''', (shift_id, fuel.amount, fuel.timestamp))

        conn.commit()
        conn.close()

        print(f"✅ Смена #{shift_id} добавлена для водителя {shift.driver_name}")
        return shift_id

    def get_all_shifts(self) -> List[DriverShift]:
        """Получаем все смены"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM driver_shifts ORDER BY shift_date DESC, created_at DESC
        ''')

        shifts = []
        for row in cursor.fetchall():
            shift = DriverShift(
                id=row[0],
                driver_name=row[1],
                car_number=row[2],
                shift_date=datetime.strptime(row[3], '%Y-%m-%d').date(),
                start_time=datetime.strptime(row[4], '%H:%M:%S').time(),
                end_time=datetime.strptime(row[5], '%H:%M:%S').time(),
                start_mileage=row[6],
                end_mileage=row[7],
                total_income=row[8],
                cash_income=row[9],
                card_income=row[10],
                created_at=datetime.strptime(row[17], '%Y-%m-%d %H:%M:%S')
            )
            shifts.append(shift)

        conn.close()
        return shifts

    def get_all_drivers(self):
        """Получить список всех водителей"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('SELECT DISTINCT driver_name FROM driver_shifts ORDER BY driver_name')
        drivers = [row[0] for row in cursor.fetchall()]

        conn.close()
        return drivers

    def get_all_cars(self):
        """Получить список всех автомобилей"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('SELECT DISTINCT car_number FROM driver_shifts ORDER BY car_number')
        cars = [row[0] for row in cursor.fetchall()]

        conn.close()
        return cars

    def get_filtered_shifts(self, driver_name=None, car_number=None, date_from=None, date_to=None):
        """Получить смены с фильтрами"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        query = 'SELECT * FROM driver_shifts WHERE 1=1'
        params = []

        if driver_name:
            query += ' AND driver_name = ?'
            params.append(driver_name)

        if car_number:
            query += ' AND car_number = ?'
            params.append(car_number)

        if date_from:
            query += ' AND shift_date >= ?'
            params.append(date_from)

        if date_to:
            query += ' AND shift_date <= ?'
            params.append(date_to)

        query += ' ORDER BY shift_date DESC, created_at DESC'

        cursor.execute(query, params)

        shifts = []
        for row in cursor.fetchall():
            shift = DriverShift(
                id=row[0],
                driver_name=row[1],
                car_number=row[2],
                shift_date=datetime.strptime(row[3], '%Y-%m-%d').date(),
                start_time=datetime.strptime(row[4], '%H:%M:%S').time(),
                end_time=datetime.strptime(row[5], '%H:%M:%S').time(),
                start_mileage=row[6],
                end_mileage=row[7],
                total_income=row[8],
                cash_income=row[9],
                card_income=row[10],
                created_at=datetime.strptime(row[17], '%Y-%m-%d %H:%M:%S')
            )
            shifts.append(shift)

        conn.close()
        return shifts

    def get_shift_by_id(self, shift_id: int) -> Optional[DriverShift]:
        """Получаем смену по ID"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM driver_shifts WHERE id = ?', (shift_id,))
        row = cursor.fetchone()

        if not row:
            return None

        shift = DriverShift(
            id=row[0],
            driver_name=row[1],
            car_number=row[2],
            shift_date=datetime.strptime(row[3], '%Y-%m-%d').date(),
            start_time=datetime.strptime(row[4], '%H:%M:%S').time(),
            end_time=datetime.strptime(row[5], '%H:%M:%S').time(),
            start_mileage=row[6],
            end_mileage=row[7],
            total_income=row[8],
            cash_income=row[9],
            card_income=row[10],
            created_at=datetime.strptime(row[17], '%Y-%m-%d %H:%M:%S')
        )

        # Получаем заправки для этой смены
        cursor.execute('SELECT amount, refill_time FROM fuel_refills WHERE shift_id = ?', (shift_id,))
        for fuel_row in cursor.fetchall():
            shift.fuel_refills.append(FuelRefill(
                amount=fuel_row[0],
                timestamp=datetime.strptime(fuel_row[1], '%Y-%m-%d %H:%M:%S')
            ))

        conn.close()
        return shift

    def check_connection(self):
        """Проверка подключения к базе"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            conn.close()
            return True
        except Exception as e:
            print(f"❌ Ошибка подключения к БД: {e}")
            return False