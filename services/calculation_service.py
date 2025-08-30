from typing import List, Optional, Dict
from datetime import datetime
import logging
import json

from database.excel_database import excel_db
from services.reading_service import ReadingService
from services.office_service import OfficeService

logger = logging.getLogger(__name__)

class CalculationService:
    """Сервис для расчётов коммунальных платежей"""
    
    # Тарифы (можно вынести в настройки)
    TARIFFS = {
        'electricity': 5.5,  # руб/кВт*ч
        'cold_water': 35.0,  # руб/м³
        'hot_water': 180.0   # руб/м³
    }
    
    @staticmethod
    def calculate_tenant_bill(tenant_id: int, period_month: int, period_year: int) -> dict:
        """Расчёт счёта для арендатора"""
        try:
            # Получаем арендатора
            tenant = excel_db.get_tenant(tenant_id)
            if not tenant:
                raise ValueError(f"Арендатор с ID {tenant_id} не найден")
            
            # Проверяем, есть ли уже расчёт за этот период
            existing_calcs = excel_db.get_calculations(tenant_id=tenant_id, 
                                                     period_month=period_month, 
                                                     period_year=period_year)
            
            if existing_calcs:
                return existing_calcs[0]
            
            # Получаем показания арендатора
            tenant_readings = excel_db.get_readings(tenant_id=tenant_id, 
                                                  period_month=period_month, 
                                                  period_year=period_year)
            
            # Расчёт по каждому типу ресурса
            electricity_amount = 0.0
            cold_water_amount = 0.0
            hot_water_amount = 0.0
            
            electricity_reading = 0.0
            cold_water_readings = {}
            hot_water_readings = {}
            
            for reading in tenant_readings:
                if not reading.get('is_common'):
                    consumption = ReadingService.get_consumption(
                        reading['meter_id'], period_month, period_year
                    )
                    
                    # Получаем тип счётчика
                    meter = excel_db.get_meter(reading['meter_id'])
                    if meter:
                        meter_type = meter['meter_type']
                        
                        if meter_type == 'electricity':
                            electricity_amount = consumption * CalculationService.TARIFFS['electricity']
                            electricity_reading = consumption
                        elif meter_type == 'cold_water':
                            cold_water_amount += consumption * CalculationService.TARIFFS['cold_water']
                            cold_water_readings[meter['name']] = consumption
                        elif meter_type == 'hot_water':
                            hot_water_amount += consumption * CalculationService.TARIFFS['hot_water']
                            hot_water_readings[meter['name']] = consumption
            
            # Расчёт МОП (мест общего пользования)
            mop_amount = CalculationService._calculate_mop_amount(
                tenant, period_month, period_year
            )
            
            # Общая сумма
            total_amount = (tenant['rent_amount'] + electricity_amount + 
                          cold_water_amount + hot_water_amount + mop_amount)
            
            # Создаём расчёт
            calculation = excel_db.add_calculation(
                tenant_id=tenant_id,
                period_month=period_month,
                period_year=period_year,
                rent_amount=tenant['rent_amount'],
                electricity_amount=electricity_amount,
                cold_water_amount=cold_water_amount,
                hot_water_amount=hot_water_amount,
                mop_amount=mop_amount,
                total_amount=total_amount,
                electricity_reading=electricity_reading,
                cold_water_readings=json.dumps(cold_water_readings),
                hot_water_readings=json.dumps(hot_water_readings)
            )
            
            return calculation
            
        except Exception as e:
            logger.error(f"Ошибка расчёта для арендатора {tenant_id}: {e}")
            raise
    
    @staticmethod
    def _calculate_mop_amount(tenant: dict, period_month: int, period_year: int) -> float:
        """Расчёт МОП для арендатора"""
        try:
            # Получаем общие показания
            common_readings = excel_db.get_readings(period_month=period_month, 
                                                  period_year=period_year)
            common_readings = [r for r in common_readings if r.get('is_common')]
            
            if not common_readings:
                return 0.0
            
            # Получаем общее потребление по типам
            common_consumption = {}
            for reading in common_readings:
                consumption = ReadingService.get_consumption(
                    reading['meter_id'], period_month, period_year
                )
                meter = excel_db.get_meter(reading['meter_id'])
                if meter:
                    meter_type = meter['meter_type']
                    if meter_type not in common_consumption:
                        common_consumption[meter_type] = 0.0
                    common_consumption[meter_type] += consumption
            
            # Получаем потребление всех арендаторов
            tenant_consumption = {}
            all_tenants = excel_db.get_tenants(active_only=True)
            
            for t in all_tenants:
                tenant_readings = excel_db.get_readings(tenant_id=t['id'], 
                                                      period_month=period_month, 
                                                      period_year=period_year)
                
                for reading in tenant_readings:
                    if not reading.get('is_common'):
                        consumption = ReadingService.get_consumption(
                            reading['meter_id'], period_month, period_year
                        )
                        meter = excel_db.get_meter(reading['meter_id'])
                        if meter:
                            meter_type = meter['meter_type']
                            if meter_type not in tenant_consumption:
                                tenant_consumption[meter_type] = 0.0
                            tenant_consumption[meter_type] += consumption
            
            # Расчёт МОП
            mop_amount = 0.0
            total_area = OfficeService.get_total_area()
            
            if total_area > 0 and tenant.get('office_id'):
                office = excel_db.get_office(tenant['office_id'])
                if office and office.get('area'):
                    tenant_share = office['area'] / total_area
                    
                    for meter_type, common_cons in common_consumption.items():
                        tenant_cons = tenant_consumption.get(meter_type, 0.0)
                        mop_cons = common_cons - tenant_cons
                        
                        if mop_cons > 0:
                            tariff = CalculationService.TARIFFS.get(meter_type, 0.0)
                            mop_amount += mop_cons * tariff * tenant_share
            
            return mop_amount
            
        except Exception as e:
            logger.error(f"Ошибка расчёта МОП: {e}")
            return 0.0
    
    @staticmethod
    def get_calculation(calculation_id: int) -> Optional[dict]:
        """Получение расчёта по ID"""
        try:
            return excel_db.get_calculation(calculation_id)
        except Exception as e:
            logger.error(f"Ошибка получения расчёта: {e}")
            return None
    
    @staticmethod
    def get_tenant_calculations(tenant_id: int, period_month: int = None, 
                              period_year: int = None) -> List[dict]:
        """Получение расчётов арендатора"""
        try:
            return excel_db.get_calculations(tenant_id=tenant_id, 
                                           period_month=period_month, 
                                           period_year=period_year)
        except Exception as e:
            logger.error(f"Ошибка получения расчётов арендатора: {e}")
            return []
    
    @staticmethod
    def get_period_calculations(period_month: int, period_year: int) -> List[dict]:
        """Получение всех расчётов за период"""
        try:
            return excel_db.get_calculations(period_month=period_month, 
                                           period_year=period_year)
        except Exception as e:
            logger.error(f"Ошибка получения расчётов за период: {e}")
            return []
    
    @staticmethod
    def calculate_all_tenants(period_month: int, period_year: int) -> List[dict]:
        """Расчёт для всех арендаторов за период"""
        try:
            tenants = excel_db.get_tenants(active_only=True)
            calculations = []
            
            for tenant in tenants:
                try:
                    calc = CalculationService.calculate_tenant_bill(
                        tenant['id'], period_month, period_year
                    )
                    calculations.append(calc)
                except Exception as e:
                    logger.error(f"Ошибка расчёта для арендатора {tenant['id']}: {e}")
            
            return calculations
            
        except Exception as e:
            logger.error(f"Ошибка расчёта для всех арендаторов: {e}")
            return []
    
    @staticmethod
    def mark_as_paid(calculation_id: int) -> bool:
        """Отметить расчёт как оплаченный"""
        try:
            return excel_db.mark_calculation_as_paid(calculation_id)
        except Exception as e:
            logger.error(f"Ошибка отметки оплаты: {e}")
            return False
    
    @staticmethod
    def get_tariffs() -> Dict[str, float]:
        """Получение текущих тарифов"""
        return CalculationService.TARIFFS.copy()
    
    @staticmethod
    def update_tariffs(tariffs: Dict[str, float]):
        """Обновление тарифов"""
        CalculationService.TARIFFS.update(tariffs) 