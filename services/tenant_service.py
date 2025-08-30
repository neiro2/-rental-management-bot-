from typing import List, Optional
from datetime import datetime
import logging

from database.excel_database import excel_db

logger = logging.getLogger(__name__)

class TenantService:
    """Сервис для работы с арендаторами"""
    
    @staticmethod
    def create_tenant(full_name: str, office_id: int, rent_amount: float, 
                     phone: str = None, email: str = None) -> dict:
        """Создание нового арендатора"""
        try:
            tenant = excel_db.add_tenant(full_name, office_id, rent_amount, phone, email)
            return tenant
        except Exception as e:
            logger.error(f"Ошибка создания арендатора: {e}")
            raise
    
    @staticmethod
    def get_tenant(tenant_id: int) -> Optional[dict]:
        """Получение арендатора по ID"""
        try:
            return excel_db.get_tenant(tenant_id)
        except Exception as e:
            logger.error(f"Ошибка получения арендатора: {e}")
            return None
    
    @staticmethod
    def get_all_tenants(active_only: bool = True) -> List[dict]:
        """Получение всех арендаторов"""
        try:
            return excel_db.get_tenants(active_only)
        except Exception as e:
            logger.error(f"Ошибка получения арендаторов: {e}")
            return []
    
    @staticmethod
    def get_tenants_by_office(office_id: int, active_only: bool = True) -> List[dict]:
        """Получение арендаторов по кабинету"""
        try:
            tenants = excel_db.get_tenants(active_only)
            return [t for t in tenants if t['office_id'] == office_id]
        except Exception as e:
            logger.error(f"Ошибка получения арендаторов по кабинету: {e}")
            return []
    
    @staticmethod
    def update_tenant(tenant_id: int, **kwargs) -> Optional[dict]:
        """Обновление данных арендатора"""
        try:
            return excel_db.update_tenant(tenant_id, **kwargs)
        except Exception as e:
            logger.error(f"Ошибка обновления арендатора: {e}")
            return None
    
    @staticmethod
    def delete_tenant(tenant_id: int) -> bool:
        """Удаление арендатора (мягкое удаление)"""
        try:
            return excel_db.delete_tenant(tenant_id)
        except Exception as e:
            logger.error(f"Ошибка удаления арендатора: {e}")
            return False
    
    @staticmethod
    def get_tenant_with_office(tenant_id: int) -> Optional[dict]:
        """Получение арендатора с информацией о кабинете"""
        try:
            tenant = excel_db.get_tenant(tenant_id)
            if tenant:
                office = excel_db.get_office(tenant['office_id'])
                if office:
                    tenant['office'] = office
            return tenant
        except Exception as e:
            logger.error(f"Ошибка получения арендатора с кабинетом: {e}")
            return None
    
    @staticmethod
    def get_all_tenants_with_offices(active_only: bool = True) -> List[dict]:
        """Получение всех арендаторов с информацией о кабинетах"""
        try:
            tenants = excel_db.get_tenants(active_only)
            offices = {o['id']: o for o in excel_db.get_offices()}
            
            for tenant in tenants:
                if tenant['office_id'] in offices:
                    tenant['office'] = offices[tenant['office_id']]
            
            return tenants
        except Exception as e:
            logger.error(f"Ошибка получения арендаторов с кабинетами: {e}")
            return [] 