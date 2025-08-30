from typing import List, Optional
from datetime import datetime
import logging

from database.excel_database import excel_db

logger = logging.getLogger(__name__)

class MeterService:
    """Сервис для работы со счётчиками"""
    
    @staticmethod
    def create_meter(name: str, meter_type: str, office_id: int = None, is_common: bool = False) -> dict:
        """Создание нового счётчика"""
        try:
            meter = excel_db.add_meter(name, meter_type, office_id, is_common)
            return meter
        except Exception as e:
            logger.error(f"Ошибка создания счётчика: {e}")
            raise
    
    @staticmethod
    def get_meter(meter_id: int) -> Optional[dict]:
        """Получение счётчика по ID"""
        try:
            return excel_db.get_meter(meter_id)
        except Exception as e:
            logger.error(f"Ошибка получения счётчика: {e}")
            return None
    
    @staticmethod
    def get_meters_by_type(meter_type: str, is_common: bool = None) -> List[dict]:
        """Получение счётчиков по типу"""
        try:
            return excel_db.get_meters(meter_type, is_common)
        except Exception as e:
            logger.error(f"Ошибка получения счётчиков по типу: {e}")
            return []
    
    @staticmethod
    def get_meters_by_office(office_id: int) -> List[dict]:
        """Получение счётчиков кабинета"""
        try:
            meters = excel_db.get_meters()
            return [m for m in meters if m['office_id'] == office_id]
        except Exception as e:
            logger.error(f"Ошибка получения счётчиков кабинета: {e}")
            return []
    
    @staticmethod
    def get_common_meters() -> List[dict]:
        """Получение общих счётчиков"""
        try:
            return excel_db.get_meters(is_common=True)
        except Exception as e:
            logger.error(f"Ошибка получения общих счётчиков: {e}")
            return []
    
    @staticmethod
    def update_meter(meter_id: int, **kwargs) -> Optional[dict]:
        """Обновление данных счётчика"""
        try:
            return excel_db.update_meter(meter_id, **kwargs)
        except Exception as e:
            logger.error(f"Ошибка обновления счётчика: {e}")
            return None
    
    @staticmethod
    def delete_meter(meter_id: int) -> bool:
        """Удаление счётчика (мягкое удаление)"""
        try:
            return excel_db.delete_meter(meter_id)
        except Exception as e:
            logger.error(f"Ошибка удаления счётчика: {e}")
            return False
    
    @staticmethod
    def get_meter_types() -> List[str]:
        """Получение всех типов счётчиков"""
        return ['electricity', 'cold_water', 'hot_water']
    
    @staticmethod
    def get_meter_type_name(meter_type: str) -> str:
        """Получение названия типа счётчика"""
        type_names = {
            'electricity': 'Электричество',
            'cold_water': 'Холодная вода',
            'hot_water': 'Горячая вода'
        }
        return type_names.get(meter_type, meter_type) 