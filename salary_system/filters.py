from typing import List, Optional
from datetime import datetime
from .database import SalaryDatabase


class ShiftFilters:
    def __init__(self, db: SalaryDatabase):
        self.db = db

    def get_all_drivers(self) -> List[str]:
        """Получить список всех водителей"""
        return self.db.get_all_drivers()

    def get_all_cars(self) -> List[str]:
        """Получить список всех автомобилей"""
        return self.db.get_all_cars()

    def get_filtered_shifts(self, driver_name: Optional[str] = None,
                          car_number: Optional[str] = None,
                          date_from: Optional[str] = None,
                          date_to: Optional[str] = None):
        """Получить смены с фильтрами"""
        return self.db.get_filtered_shifts(driver_name, car_number, date_from, date_to)

    def get_filter_options(self):
        """Получить все опции для фильтров"""
        return {
            'drivers': self.get_all_drivers(),
            'cars': self.get_all_cars()
        }