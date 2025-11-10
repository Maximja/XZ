from typing import Dict, Any
from .models import DriverShift


class SalaryCalculator:
    @staticmethod
    def calculate_shift_settlement(shift: DriverShift) -> Dict[str, Any]:
        """Рассчитывает все показатели для смены по схеме 50/50"""

        total_fuel_cost = sum(fuel.amount for fuel in shift.fuel_refills)
        net_income = shift.total_income - total_fuel_cost

        # Основной расчет 50/50
        driver_income = net_income * 0.5
        company_income = net_income * 0.5

        # Расчет по типам оплаты
        driver_cash_payment = shift.cash_income * 0.5
        driver_card_payment = shift.card_income * 0.5

        # Итоговый расчет с водителем
        total_driver_earned = driver_income
        cash_from_driver = shift.cash_income - driver_cash_payment

        # Если налички меньше чем заработал водитель - компания должна доплатить
        if shift.cash_income < driver_income:
            final_settlement = shift.cash_income - driver_income  # отрицательное число
            settlement_description = f"Компания должна доплатить водителю: {abs(final_settlement):.2f} руб."
        else:
            final_settlement = shift.cash_income - driver_income
            settlement_description = f"Водитель должен сдать в кассу: {final_settlement:.2f} руб."

        return {
            'total_income': shift.total_income,
            'cash_income': shift.cash_income,
            'card_income': shift.card_income,
            'total_fuel_cost': total_fuel_cost,
            'net_income': net_income,
            'driver_income': driver_income,
            'company_income': company_income,
            'driver_cash_payment': driver_cash_payment,
            'driver_card_payment': driver_card_payment,
            'final_settlement': final_settlement,
            'settlement_description': settlement_description,
            'mileage': shift.end_mileage - shift.start_mileage
        }