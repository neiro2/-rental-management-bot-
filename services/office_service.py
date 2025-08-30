from typing import List, Optional
from datetime import datetime
import logging

from database.excel_database import excel_db

logger = logging.getLogger(__name__)

class OfficeService:
    """Сервис для работы с кабинетами"""
    
    @staticmethod
    def create_office(name: str, area: float = None) -> dict:
        """Создание нового кабинета"""
        try:
            office = excel_db.add_office(name, area)
            return office
        except Exception as e:
            logger.error(f"Ошибка создания кабинета: {e}")
            raise
    
    @staticmethod
    def get_office(office_id: int) -> Optional[dict]:
        """Получение кабинета по ID"""
        try:
            return excel_db.get_office(office_id)
        except Exception as e:
            logger.error(f"Ошибка получения кабинета: {e}")
            return None
    
    @staticmethod
    def get_all_offices(active_only: bool = True) -> List[dict]:
        """Получение всех кабинетов"""
        try:
            return excel_db.get_offices(active_only)
        except Exception as e:
            logger.error(f"Ошибка получения кабинетов: {e}")
            return []
    
    @staticmethod
    def update_office(office_id: int, **kwargs) -> Optional[dict]:
        """Обновление данных кабинета"""
        try:
            return excel_db.update_office(office_id, **kwargs)
        except Exception as e:
            logger.error(f"Ошибка обновления кабинета: {e}")
            return None
    
    @staticmethod
    def delete_office(office_id: int) -> bool:
        """Удаление кабинета (мягкое удаление)"""
        try:
            return excel_db.delete_office(office_id)
        except Exception as e:
            logger.error(f"Ошибка удаления кабинета: {e}")
            return False
    
    @staticmethod
    def get_office_with_tenants(office_id: int) -> Optional[dict]:
        """Получение кабинета с информацией об арендаторах"""
        try:
            office = excel_db.get_office(office_id)
            if office:
                tenants = excel_db.get_tenants()
                office['tenants'] = [t for t in tenants if t['office_id'] == office_id]
            return office
        except Exception as e:
            logger.error(f"Ошибка получения кабинета с арендаторами: {e}")
            return None
    
    @staticmethod
    def get_office_with_meters(office_id: int) -> Optional[dict]:
        """Получение кабинета с информацией о счётчиках"""
        try:
            office = excel_db.get_office(office_id)
            if office:
                meters = excel_db.get_meters()
                office['meters'] = [m for m in meters if m['office_id'] == office_id]
            return office
        except Exception as e:
            logger.error(f"Ошибка получения кабинета со счётчиками: {e}")
            return None
    
    @staticmethod
    def get_available_offices() -> List[dict]:
        """Получение свободных кабинетов (без активных арендаторов)"""
        try:
            offices = excel_db.get_offices()
            tenants = excel_db.get_tenants(active_only=True)
            occupied_office_ids = {t['office_id'] for t in tenants}
            
            return [o for o in offices if o['id'] not in occupied_office_ids]
        except Exception as e:
            logger.error(f"Ошибка получения свободных кабинетов: {e}")
            return []
    
    @staticmethod
    def get_total_area() -> float:
        """Получение общей площади всех активных кабинетов"""
        try:
            offices = excel_db.get_offices(active_only=True)
            return sum(o.get('area', 0) for o in offices if o.get('area'))
        except Exception as e:
            logger.error(f"Ошибка получения общей площади: {e}")
            return 0.0 