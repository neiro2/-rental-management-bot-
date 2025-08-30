import pandas as pd
import json
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ExcelDatabase:
    """База данных на основе Excel файла"""
    
    def __init__(self, db_file: str = "rental_database.xlsx"):
        self.db_file = db_file
        self.sheets = {
            'tenants': 'Арендаторы',
            'offices': 'Кабинеты', 
            'meters': 'Счётчики',
            'readings': 'Показания',
            'calculations': 'Расчёты',
            'settings': 'Настройки'
        }
        self._init_database()
    
    def _init_database(self):
        """Инициализация базы данных"""
        if not os.path.exists(self.db_file):
            self._create_database()
        else:
            logger.info(f"База данных {self.db_file} уже существует")
    
    def _create_database(self):
        """Создание новой базы данных"""
        try:
            with pd.ExcelWriter(self.db_file, engine='openpyxl') as writer:
                # Создаём листы с пустыми DataFrame
                
                # Арендаторы
                tenants_df = pd.DataFrame(columns=[
                    'id', 'full_name', 'phone', 'email', 'office_id', 
                    'rent_amount', 'is_active', 'created_at', 'updated_at'
                ])
                tenants_df.to_excel(writer, sheet_name=self.sheets['tenants'], index=False)
                
                # Кабинеты
                offices_df = pd.DataFrame(columns=[
                    'id', 'name', 'area', 'is_active', 'created_at', 'updated_at'
                ])
                offices_df.to_excel(writer, sheet_name=self.sheets['offices'], index=False)
                
                # Счётчики
                meters_df = pd.DataFrame(columns=[
                    'id', 'name', 'meter_type', 'office_id', 'is_common', 
                    'is_active', 'created_at', 'updated_at'
                ])
                meters_df.to_excel(writer, sheet_name=self.sheets['meters'], index=False)
                
                # Показания
                readings_df = pd.DataFrame(columns=[
                    'id', 'meter_id', 'tenant_id', 'reading_value', 'reading_date',
                    'period_month', 'period_year', 'is_common', 'notes', 'created_at'
                ])
                readings_df.to_excel(writer, sheet_name=self.sheets['readings'], index=False)
                
                # Расчёты
                calculations_df = pd.DataFrame(columns=[
                    'id', 'tenant_id', 'period_month', 'period_year',
                    'rent_amount', 'electricity_amount', 'cold_water_amount', 
                    'hot_water_amount', 'mop_amount', 'total_amount',
                    'electricity_reading', 'cold_water_readings', 'hot_water_readings',
                    'is_paid', 'created_at', 'updated_at'
                ])
                calculations_df.to_excel(writer, sheet_name=self.sheets['calculations'], index=False)
                
                # Настройки
                settings_df = pd.DataFrame(columns=[
                    'id', 'key', 'value', 'description', 'created_at', 'updated_at'
                ])
                settings_df.to_excel(writer, sheet_name=self.sheets['settings'], index=False)
            
            logger.info(f"База данных {self.db_file} создана")
            
        except Exception as e:
            logger.error(f"Ошибка создания базы данных: {e}")
            raise
    
    def _get_next_id(self, sheet_name: str) -> int:
        """Получение следующего ID для записи"""
        try:
            df = pd.read_excel(self.db_file, sheet_name=sheet_name)
            if df.empty:
                return 1
            return df['id'].max() + 1
        except Exception as e:
            logger.error(f"Ошибка получения ID: {e}")
            return 1
    
    def _read_sheet(self, sheet_name: str) -> pd.DataFrame:
        """Чтение листа из Excel"""
        try:
            return pd.read_excel(self.db_file, sheet_name=sheet_name)
        except Exception as e:
            logger.error(f"Ошибка чтения листа {sheet_name}: {e}")
            return pd.DataFrame()
    
    def _write_sheet(self, sheet_name: str, df: pd.DataFrame):
        """Запись листа в Excel"""
        try:
            with pd.ExcelWriter(self.db_file, engine='openpyxl', mode='a', 
                              if_sheet_exists='replace') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        except Exception as e:
            logger.error(f"Ошибка записи листа {sheet_name}: {e}")
            raise
    
    def _update_sheet(self, sheet_name: str, df: pd.DataFrame):
        """Обновление листа в Excel"""
        try:
            # Читаем все листы
            with pd.ExcelWriter(self.db_file, engine='openpyxl', mode='a', 
                              if_sheet_exists='replace') as writer:
                # Записываем обновлённый лист
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        except Exception as e:
            logger.error(f"Ошибка обновления листа {sheet_name}: {e}")
            raise
    
    # Методы для работы с арендаторами
    def add_tenant(self, full_name: str, office_id: int, rent_amount: float, 
                  phone: str = None, email: str = None) -> Dict:
        """Добавление арендатора"""
        df = self._read_sheet(self.sheets['tenants'])
        
        tenant_id = self._get_next_id(self.sheets['tenants'])
        now = datetime.now()
        
        new_tenant = {
            'id': tenant_id,
            'full_name': full_name,
            'phone': phone,
            'email': email,
            'office_id': office_id,
            'rent_amount': rent_amount,
            'is_active': True,
            'created_at': now,
            'updated_at': now
        }
        
        df = pd.concat([df, pd.DataFrame([new_tenant])], ignore_index=True)
        self._update_sheet(self.sheets['tenants'], df)
        
        logger.info(f"Добавлен арендатор: {full_name}")
        return new_tenant
    
    def get_tenants(self, active_only: bool = True) -> List[Dict]:
        """Получение списка арендаторов"""
        df = self._read_sheet(self.sheets['tenants'])
        
        if active_only:
            df = df[df['is_active'] == True]
        
        return df.to_dict('records')
    
    def get_tenant(self, tenant_id: int) -> Optional[Dict]:
        """Получение арендатора по ID"""
        df = self._read_sheet(self.sheets['tenants'])
        tenant = df[df['id'] == tenant_id]
        
        if tenant.empty:
            return None
        
        return tenant.iloc[0].to_dict()
    
    def update_tenant(self, tenant_id: int, **kwargs) -> Optional[Dict]:
        """Обновление арендатора"""
        df = self._read_sheet(self.sheets['tenants'])
        
        if tenant_id not in df['id'].values:
            return None
        
        for key, value in kwargs.items():
            if key in df.columns:
                df.loc[df['id'] == tenant_id, key] = value
        
        df.loc[df['id'] == tenant_id, 'updated_at'] = datetime.now()
        
        self._update_sheet(self.sheets['tenants'], df)
        
        return self.get_tenant(tenant_id)
    
    def delete_tenant(self, tenant_id: int) -> bool:
        """Удаление арендатора (мягкое удаление)"""
        return self.update_tenant(tenant_id, is_active=False) is not None
    
    # Методы для работы с кабинетами
    def add_office(self, name: str, area: float = None) -> Dict:
        """Добавление кабинета"""
        df = self._read_sheet(self.sheets['offices'])
        
        office_id = self._get_next_id(self.sheets['offices'])
        now = datetime.now()
        
        new_office = {
            'id': office_id,
            'name': name,
            'area': area,
            'is_active': True,
            'created_at': now,
            'updated_at': now
        }
        
        df = pd.concat([df, pd.DataFrame([new_office])], ignore_index=True)
        self._update_sheet(self.sheets['offices'], df)
        
        logger.info(f"Добавлен кабинет: {name}")
        return new_office
    
    def get_offices(self, active_only: bool = True) -> List[Dict]:
        """Получение списка кабинетов"""
        df = self._read_sheet(self.sheets['offices'])
        
        if active_only:
            df = df[df['is_active'] == True]
        
        return df.to_dict('records')
    
    def get_office(self, office_id: int) -> Optional[Dict]:
        """Получение кабинета по ID"""
        df = self._read_sheet(self.sheets['offices'])
        office = df[df['id'] == office_id]
        
        if office.empty:
            return None
        
        return office.iloc[0].to_dict()
    
    # Методы для работы со счётчиками
    def add_meter(self, name: str, meter_type: str, office_id: int = None, 
                 is_common: bool = False) -> Dict:
        """Добавление счётчика"""
        df = self._read_sheet(self.sheets['meters'])
        
        meter_id = self._get_next_id(self.sheets['meters'])
        now = datetime.now()
        
        new_meter = {
            'id': meter_id,
            'name': name,
            'meter_type': meter_type,
            'office_id': office_id,
            'is_common': is_common,
            'is_active': True,
            'created_at': now,
            'updated_at': now
        }
        
        df = pd.concat([df, pd.DataFrame([new_meter])], ignore_index=True)
        self._update_sheet(self.sheets['meters'], df)
        
        logger.info(f"Добавлен счётчик: {name}")
        return new_meter
    
    def get_meters(self, meter_type: str = None, is_common: bool = None) -> List[Dict]:
        """Получение списка счётчиков"""
        df = self._read_sheet(self.sheets['meters'])
        df = df[df['is_active'] == True]
        
        if meter_type:
            df = df[df['meter_type'] == meter_type]
        
        if is_common is not None:
            df = df[df['is_common'] == is_common]
        
        return df.to_dict('records')
    
    # Методы для работы с показаниями
    def add_reading(self, meter_id: int, reading_value: float, reading_date: datetime,
                   period_month: int, period_year: int, tenant_id: int = None,
                   is_common: bool = False, notes: str = None) -> Dict:
        """Добавление показаний"""
        df = self._read_sheet(self.sheets['readings'])
        
        reading_id = self._get_next_id(self.sheets['readings'])
        now = datetime.now()
        
        new_reading = {
            'id': reading_id,
            'meter_id': meter_id,
            'tenant_id': tenant_id,
            'reading_value': reading_value,
            'reading_date': reading_date,
            'period_month': period_month,
            'period_year': period_year,
            'is_common': is_common,
            'notes': notes,
            'created_at': now
        }
        
        df = pd.concat([df, pd.DataFrame([new_reading])], ignore_index=True)
        self._update_sheet(self.sheets['readings'], df)
        
        logger.info(f"Добавлены показания: {reading_value}")
        return new_reading
    
    def get_readings(self, meter_id: int = None, tenant_id: int = None, 
                    period_month: int = None, period_year: int = None) -> List[Dict]:
        """Получение показаний"""
        df = self._read_sheet(self.sheets['readings'])
        
        if meter_id:
            df = df[df['meter_id'] == meter_id]
        
        if tenant_id:
            df = df[df['tenant_id'] == tenant_id]
        
        if period_month:
            df = df[df['period_month'] == period_month]
        
        if period_year:
            df = df[df['period_year'] == period_year]
        
        return df.to_dict('records')
    
    # Методы для работы с расчётами
    def add_calculation(self, tenant_id: int, period_month: int, period_year: int,
                       rent_amount: float, electricity_amount: float, cold_water_amount: float,
                       hot_water_amount: float, mop_amount: float, total_amount: float,
                       electricity_reading: float, cold_water_readings: str, 
                       hot_water_readings: str) -> Dict:
        """Добавление расчёта"""
        df = self._read_sheet(self.sheets['calculations'])
        
        calc_id = self._get_next_id(self.sheets['calculations'])
        now = datetime.now()
        
        new_calculation = {
            'id': calc_id,
            'tenant_id': tenant_id,
            'period_month': period_month,
            'period_year': period_year,
            'rent_amount': rent_amount,
            'electricity_amount': electricity_amount,
            'cold_water_amount': cold_water_amount,
            'hot_water_amount': hot_water_amount,
            'mop_amount': mop_amount,
            'total_amount': total_amount,
            'electricity_reading': electricity_reading,
            'cold_water_readings': cold_water_readings,
            'hot_water_readings': hot_water_readings,
            'is_paid': False,
            'created_at': now,
            'updated_at': now
        }
        
        df = pd.concat([df, pd.DataFrame([new_calculation])], ignore_index=True)
        self._update_sheet(self.sheets['calculations'], df)
        
        logger.info(f"Добавлен расчёт для арендатора {tenant_id}")
        return new_calculation
    
    def get_calculations(self, tenant_id: int = None, period_month: int = None, 
                        period_year: int = None) -> List[Dict]:
        """Получение расчётов"""
        df = self._read_sheet(self.sheets['calculations'])
        
        if tenant_id:
            df = df[df['tenant_id'] == tenant_id]
        
        if period_month:
            df = df[df['period_month'] == period_month]
        
        if period_year:
            df = df[df['period_year'] == period_year]
        
        return df.to_dict('records')
    
    def backup_database(self, backup_file: str = None) -> str:
        """Создание резервной копии базы данных"""
        if not backup_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"rental_database_backup_{timestamp}.xlsx"
        
        import shutil
        shutil.copy2(self.db_file, backup_file)
        logger.info(f"Создана резервная копия: {backup_file}")
        return backup_file

# Глобальный экземпляр базы данных
excel_db = ExcelDatabase() 