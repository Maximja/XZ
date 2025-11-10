#!/usr/bin/env python3
"""
Главный файл для запуска системы расчета зарплат
"""

import os
import sys

# Добавляем текущую директорию в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from salary_system.web_app import SalaryWebApp

if __name__ == "__main__":
    print("=" * 50)
    print("🚗 СИСТЕМА РАСЧЕТА ЗАРПЛАТ ВОДИТЕЛЕЙ")
    print("=" * 50)

    app = SalaryWebApp()

    # Запускаем веб-приложение
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except Exception as e:
        print(f"❌ Ошибка при запуске: {e}")
        print("💡 Проверьте:")
        print("   - Доступность базы данных /root/124/shared_db/taxi_bot.db")
        print("   - Права доступа к файлу базы данных")
        print("   - Установлены ли все зависимости (Flask)")