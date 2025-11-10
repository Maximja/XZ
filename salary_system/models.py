from dataclasses import dataclass
from datetime import datetime, time
from typing import List, Optional


@dataclass
class FuelRefill:
    """Модель заправки"""
    amount: float
    timestamp: datetime


@dataclass
class DriverShift:
    """Модель смены водителя"""
    id: Optional[int] = None
    driver_name: str = ""
    car_number: str = ""
    shift_date: datetime = None
    start_time: time = None
    end_time: time = None
    start_mileage: int = 0
    end_mileage: int = 0
    total_income: float = 0.0
    cash_income: float = 0.0
    card_income: float = 0.0
    fuel_refills: List[FuelRefill] = None
    created_at: datetime = None

    def __post_init__(self):
        if self.fuel_refills is None:
            self.fuel_refills = []
        if self.shift_date is None:
            self.shift_date = datetime.now().date()
        if self.created_at is None:
            self.created_at = datetime.now()