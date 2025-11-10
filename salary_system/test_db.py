#!/usr/bin/env python3
"""
Тестовый скрипт для проверки подключения к БД
"""

import sqlite3
import os


def test_database():
    db_path = "C:/Users/EH0TIIK/Desktop/124/shared_db/taxi_bot.db"


    print(f"🔍 Проверка базы данных: {db_path}")

    # Проверяем существование файла
    if not os.path.exists(db_path):
        print(f"❌ Файл базы данных не найден: {db_path}")
        return False

    print(f"✅ Файл базы данных существует")

    try:
        # Пробуем подключиться
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Проверяем существующие таблицы
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        print("📋 Существующие таблицы в базе:")
        for table in tables:
            print(f"   - {table[0]}")

        # Проверяем наши таблицы
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('driver_shifts', 'fuel_refills')")
        our_tables = cursor.fetchall()

        if our_tables:
            print("✅ Наши таблицы уже созданы:")
            for table in our_tables:
                print(f"   - {table[0]}")
        else:
            print("ℹ️ Наши таблицы еще не созданы, они создадутся при первом запуске")

        conn.close()
        return True

    except Exception as e:
        print(f"❌ Ошибка при подключении к БД: {e}")
        return False


if __name__ == "__main__":
    test_database()