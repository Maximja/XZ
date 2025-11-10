from flask import Flask, render_template, request, jsonify, redirect, url_for
from datetime import datetime, time
from .database import SalaryDatabase
from .models import DriverShift, FuelRefill
from .calculator import SalaryCalculator
from .filters import ShiftFilters  # ← ДОБАВЬТЕ ЭТОТ ИМПОРТ
import os


class SalaryWebApp:
    def __init__(self):
        self.app = Flask(__name__)
        self.app.secret_key = 'your-secret-key-here'
        self.db = SalaryDatabase()
        self.filters = ShiftFilters(self.db)

        if self.db.check_connection():
            print("✅ Успешное подключение к базе данных")
        else:
            print("❌ Не удалось подключиться к базе данных")

        self.setup_routes()

    def setup_routes(self):
        """Настраиваем маршруты"""
        self.app.route('/')(self.shifts_list)
        self.app.route('/add', methods=['GET', 'POST'])(self.add_shift)
        self.app.route('/shift/<int:shift_id>')(self.shift_detail)
        self.app.route('/api/calculate', methods=['POST'])(self.api_calculate)
        self.app.route('/health')(self.health_check)  # ← ЭТОТ МАРШРУТ ЕСТЬ

    def health_check(self):  # ← А ЭТОГО МЕТОДА НЕТ! ДОБАВЬТЕ:
        """Проверка здоровья приложения"""
        db_status = "OK" if self.db.check_connection() else "ERROR"
        return jsonify({
            "status": "running",
            "database": db_status,
            "timestamp": datetime.now().isoformat()
        })

    def shifts_list(self):
        """Список всех смен с фильтрами"""
        try:
            # Получаем параметры фильтрации
            driver_filter = request.args.get('driver')
            car_filter = request.args.get('car')
            date_from = request.args.get('date_from')
            date_to = request.args.get('date_to')

            # Применяем фильтры
            if any([driver_filter, car_filter, date_from, date_to]):
                shifts = self.filters.get_filtered_shifts(
                    driver_name=driver_filter,
                    car_number=car_filter,
                    date_from=date_from,
                    date_to=date_to
                )
                is_filtered = True
            else:
                shifts = self.db.get_all_shifts()
                is_filtered = False

            # Получаем опции для фильтров
            filter_options = self.filters.get_filter_options()

            return render_template('shifts.html',
                                   shifts=shifts,
                                   filter_options=filter_options,
                                   current_filters={
                                       'driver': driver_filter,
                                       'car': car_filter,
                                       'date_from': date_from,
                                       'date_to': date_to
                                   },
                                   is_filtered=is_filtered)
        except Exception as e:
            return f"Ошибка при загрузке смен: {str(e)}", 500

    # ... остальные методы без изменений ...
    def add_shift(self):
        """Добавление новой смены"""
        if request.method == 'POST':
            try:
                # Получаем данные из формы
                driver_name = request.form['driver_name']
                car_number = request.form['car_number']
                shift_date = datetime.strptime(request.form['shift_date'], '%Y-%m-%d').date()
                start_time = datetime.strptime(request.form['start_time'], '%H:%M').time()
                end_time = datetime.strptime(request.form['end_time'], '%H:%M').time()
                start_mileage = int(request.form['start_mileage'])
                end_mileage = int(request.form['end_mileage'])
                total_income = float(request.form['total_income'])
                cash_income = float(request.form['cash_income'])
                card_income = float(request.form['card_income'])

                # Валидация данных
                if cash_income + card_income != total_income:
                    return "Ошибка: Сумма наличных и безналичных не равна общей выручке", 400

                if end_mileage < start_mileage:
                    return "Ошибка: Конечный пробег не может быть меньше начального", 400

                # Получаем заправки
                fuel_refills = []
                fuel_amounts = request.form.getlist('fuel_amount[]')
                fuel_times = request.form.getlist('fuel_time[]')

                for amount, fuel_time in zip(fuel_amounts, fuel_times):
                    if amount.strip():
                        fuel_refills.append(FuelRefill(
                            amount=float(amount),
                            timestamp=datetime.strptime(f"{shift_date} {fuel_time}", '%Y-%m-%d %H:%M')
                        ))

                # Создаем объект смены
                shift = DriverShift(
                    driver_name=driver_name,
                    car_number=car_number,
                    shift_date=shift_date,
                    start_time=start_time,
                    end_time=end_time,
                    start_mileage=start_mileage,
                    end_mileage=end_mileage,
                    total_income=total_income,
                    cash_income=cash_income,
                    card_income=card_income,
                    fuel_refills=fuel_refills
                )

                # Сохраняем в базу
                shift_id = self.db.add_driver_shift(shift)
                return redirect(url_for('shift_detail', shift_id=shift_id))

            except Exception as e:
                return f"Ошибка при сохранении смены: {str(e)}", 400

        # GET запрос - показываем форму
        return render_template('add_shift.html', now=datetime.now())

    def shift_detail(self, shift_id):
        """Детальная информация о смене"""
        try:
            shift = self.db.get_shift_by_id(shift_id)
            if not shift:
                return "Смена не найдена", 404

            calculation = SalaryCalculator.calculate_shift_settlement(shift)
            return render_template('shift_detail.html', shift=shift, calculation=calculation)
        except Exception as e:
            return f"Ошибка при загрузке смены: {str(e)}", 500

    def api_calculate(self):
        """API для предварительного расчета"""
        try:
            data = request.get_json()

            total_income = float(data['total_income'])
            cash_income = float(data['cash_income'])
            card_income = float(data['card_income'])
            fuel_costs = [float(cost) for cost in data.get('fuel_costs', []) if cost]

            total_fuel_cost = sum(fuel_costs)

            # Создаем временный объект для расчета
            temp_shift = DriverShift(
                total_income=total_income,
                cash_income=cash_income,
                card_income=card_income,
                fuel_refills=[FuelRefill(amount=cost, timestamp=datetime.now()) for cost in fuel_costs]
            )

            calculation = SalaryCalculator.calculate_shift_settlement(temp_shift)
            return jsonify(calculation)

        except Exception as e:
            return jsonify({'error': str(e)}), 400

    def run(self, host='0.0.0.0', port=5000, debug=True):
        """Запуск веб-приложения"""
        print(f"🚗 Запуск системы расчета зарплат...")
        print(f"📊 База данных: {self.db.db_name}")
        print(f"🌐 Веб-приложение доступно по адресу: http://{host}:{port}")
        print(f"🔧 Режим отладки: {debug}")

        self.app.run(host=host, port=port, debug=debug)


# Создаем экземпляр приложения
salary_app = SalaryWebApp()