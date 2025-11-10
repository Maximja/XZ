from flask import Blueprint, render_template, request, jsonify, redirect, url_for, session
from datetime import datetime, time
from functools import wraps
from .database import SalaryDatabase
from .models import DriverShift, FuelRefill
from .calculator import SalaryCalculator
from .filters import ShiftFilters
import os

# Создаем blueprint
salary_bp = Blueprint('salary', __name__,
                      template_folder='templates',
                      url_prefix='/salary')

# Инициализируем компоненты
db = SalaryDatabase()
filters = ShiftFilters(db)
calculator = SalaryCalculator()

# Декоратор для проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/login?next=' + request.url)
        return f(*args, **kwargs)
    return decorated_function

@salary_bp.route('/')
@login_required
def shifts_list():
    """Список всех смен с фильтрами"""
    try:
        # Получаем параметры фильтрации
        driver_filter = request.args.get('driver')
        car_filter = request.args.get('car')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')

        # Применяем фильтры
        if any([driver_filter, car_filter, date_from, date_to]):
            shifts = filters.get_filtered_shifts(
                driver_name=driver_filter,
                car_number=car_filter,
                date_from=date_from,
                date_to=date_to
            )
            is_filtered = True
        else:
            shifts = db.get_all_shifts()
            is_filtered = False

        # Получаем опции для фильтров
        filter_options = filters.get_filter_options()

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

@salary_bp.route('/add', methods=['GET', 'POST'])
@login_required
@salary_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_shift():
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
            shift_id = db.add_driver_shift(shift)

            # ИСПРАВЛЕННАЯ СТРОКА - используем прямой URL
            return redirect(f'/salary/shift/{shift_id}')

        except Exception as e:
            return f"Ошибка при сохранении смены: {str(e)}", 400

    return render_template('add_shift.html', now=datetime.now())

@salary_bp.route('/shift/<int:shift_id>')
@login_required
def shift_detail(shift_id):
    """Детальная информация о смене"""
    try:
        shift = db.get_shift_by_id(shift_id)
        if not shift:
            return "Смена не найдена", 404

        calculation = calculator.calculate_shift_settlement(shift)
        return render_template('shift_detail.html', shift=shift, calculation=calculation)
    except Exception as e:
        return f"Ошибка при загрузке смены: {str(e)}", 500

@salary_bp.route('/api/calculate', methods=['POST'])
@login_required
def api_calculate():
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

        calculation = calculator.calculate_shift_settlement(temp_shift)
        return jsonify(calculation)

    except Exception as e:
        return jsonify({'error': str(e)}), 400