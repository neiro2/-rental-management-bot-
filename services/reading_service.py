from typing import List, Optional, Dict
from datetime import datetime
import logging
import json

from database.excel_database import excel_db

logger = logging.getLogger(__name__)

class ReadingService:
    """Сервис для работы с показаниями счётчиков"""
    
    @staticmethod
    def add_reading(meter_id: int, reading_value: float, reading_date: datetime,
                   period_month: int, period_year: int, tenant_id: int = None,
                   is_common: bool = False, notes: str = None) -> dict:
        """Добавление показаний счётчика"""
        try:
            reading = excel_db.add_reading(meter_id, reading_value, reading_date,
                                         period_month, period_year, tenant_id, is_common, notes)
            return reading
        except Exception as e:
            logger.error(f"Ошибка добавления показаний: {e}")
            raise
    
    @staticmethod
    def get_reading(reading_id: int) -> Optional[dict]:
        """Получение показаний по ID"""
        try:
            return excel_db.get_reading(reading_id)
        except Exception as e:
            logger.error(f"Ошибка получения показаний: {e}")
            return None
    
    @staticmethod
    def get_readings_by_meter(meter_id: int, period_month: int = None, 
                            period_year: int = None) -> List[dict]:
        """Получение показаний по счётчику"""
        try:
            return excel_db.get_readings(meter_id=meter_id, period_month=period_month, 
                                       period_year=period_year)
        except Exception as e:
            logger.error(f"Ошибка получения показаний по счётчику: {e}")
            return []
    
    @staticmethod
    def get_readings_by_tenant(tenant_id: int, period_month: int = None, 
                             period_year: int = None) -> List[dict]:
        """Получение показаний по арендатору"""
        try:
            return excel_db.get_readings(tenant_id=tenant_id, period_month=period_month, 
                                       period_year=period_year)
        except Exception as e:
            logger.error(f"Ошибка получения показаний по арендатору: {e}")
            return []
    
    @staticmethod
    def get_common_readings(period_month: int, period_year: int) -> List[dict]:
        """Получение общих показаний за период"""
        try:
            readings = excel_db.get_readings(period_month=period_month, period_year=period_year)
            return [r for r in readings if r.get('is_common')]
        except Exception as e:
            logger.error(f"Ошибка получения общих показаний: {e}")
            return []
    
    @staticmethod
    def get_latest_reading(meter_id: int, is_common: bool = False) -> Optional[dict]:
        """Получение последних показаний счётчика"""
        try:
            readings = excel_db.get_readings(meter_id=meter_id)
            if is_common:
                readings = [r for r in readings if r.get('is_common')]
            else:
                readings = [r for r in readings if not r.get('is_common')]
            
            if readings:
                # Сортируем по дате и возвращаем последние
                readings.sort(key=lambda x: (x['period_year'], x['period_month']), reverse=True)
                return readings[0]
            return None
        except Exception as e:
            logger.error(f"Ошибка получения последних показаний: {e}")
            return None
    
    @staticmethod
    def update_reading(reading_id: int, reading_value: float, notes: str = None) -> Optional[dict]:
        """Обновление показаний"""
        try:
            return excel_db.update_reading(reading_id, reading_value, notes)
        except Exception as e:
            logger.error(f"Ошибка обновления показаний: {e}")
            return None
    
    @staticmethod
    def delete_reading(reading_id: int) -> bool:
        """Удаление показаний"""
        try:
            return excel_db.delete_reading(reading_id)
        except Exception as e:
            logger.error(f"Ошибка удаления показаний: {e}")
            return False
    
    @staticmethod
    def get_consumption(meter_id: int, period_month: int, period_year: int) -> float:
        """Расчёт потребления за период"""
        try:
            # Получаем текущие показания
            current_readings = excel_db.get_readings(meter_id=meter_id, 
                                                   period_month=period_month, 
                                                   period_year=period_year)
            
            if not current_readings:
                return 0.0
            
            current = current_readings[0]
            
            # Получаем предыдущие показания
            prev_month = period_month - 1
            prev_year = period_year
            
            if prev_month == 0:
                prev_month = 12
                prev_year -= 1
            
            previous_readings = excel_db.get_readings(meter_id=meter_id, 
                                                    period_month=prev_month, 
                                                    period_year=prev_year)
            
            if not previous_readings:
                return current['reading_value']
            
            previous = previous_readings[0]
            
            return current['reading_value'] - previous['reading_value']
            
        except Exception as e:
            logger.error(f"Ошибка расчёта потребления: {e}")
            return 0.0
    
    @staticmethod
    def get_total_consumption_by_type(meter_type: str, period_month: int, 
                                    period_year: int, is_common: bool = False) -> float:
        """Получение общего потребления по типу счётчика"""
        try:
            meters = excel_db.get_meters(meter_type, is_common)
            total_consumption = 0.0
            
            for meter in meters:
                consumption = ReadingService.get_consumption(meter['id'], period_month, period_year)
                total_consumption += consumption
            
            return total_consumption
            
        except Exception as e:
            logger.error(f"Ошибка получения общего потребления: {e}")
            return 0.0 