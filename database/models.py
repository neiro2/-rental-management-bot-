from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
from typing import List, Optional

Base = declarative_base()

class Tenant(Base):
    """Модель арендатора"""
    __tablename__ = 'tenants'
    
    id = Column(Integer, primary_key=True)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(20))
    email = Column(String(255))
    office_id = Column(Integer, ForeignKey('offices.id'))
    rent_amount = Column(Float, nullable=False, default=0.0)  # Фиксированная сумма аренды
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    office = relationship("Office", back_populates="tenants")
    meter_readings = relationship("MeterReading", back_populates="tenant")

class Office(Base):
    """Модель кабинета"""
    __tablename__ = 'offices'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)  # Номер или название кабинета
    area = Column(Float)  # Площадь кабинета для расчёта МОП
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    tenants = relationship("Tenant", back_populates="office")
    meters = relationship("Meter", back_populates="office")

class Meter(Base):
    """Модель счётчика"""
    __tablename__ = 'meters'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)  # Название счётчика
    meter_type = Column(String(20), nullable=False)  # 'electricity', 'cold_water', 'hot_water'
    office_id = Column(Integer, ForeignKey('offices.id'), nullable=True)  # None для общих счётчиков
    is_common = Column(Boolean, default=False)  # True для общих счётчиков
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    office = relationship("Office", back_populates="meters")
    readings = relationship("MeterReading", back_populates="meter")

class MeterReading(Base):
    """Модель показаний счётчика"""
    __tablename__ = 'meter_readings'
    
    id = Column(Integer, primary_key=True)
    meter_id = Column(Integer, ForeignKey('meters.id'), nullable=False)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=True)  # None для общих показаний
    reading_value = Column(Float, nullable=False)
    reading_date = Column(DateTime, nullable=False)
    period_month = Column(Integer, nullable=False)  # Месяц (1-12)
    period_year = Column(Integer, nullable=False)   # Год
    is_common = Column(Boolean, default=False)  # True для общих показаний
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Связи
    meter = relationship("Meter", back_populates="readings")
    tenant = relationship("Tenant", back_populates="meter_readings")

class Calculation(Base):
    """Модель расчётов"""
    __tablename__ = 'calculations'
    
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    period_month = Column(Integer, nullable=False)
    period_year = Column(Integer, nullable=False)
    
    # Суммы
    rent_amount = Column(Float, default=0.0)
    electricity_amount = Column(Float, default=0.0)
    cold_water_amount = Column(Float, default=0.0)
    hot_water_amount = Column(Float, default=0.0)
    mop_amount = Column(Float, default=0.0)  # Места общего пользования
    total_amount = Column(Float, default=0.0)
    
    # Показания
    electricity_reading = Column(Float, default=0.0)
    cold_water_readings = Column(Text)  # JSON с показаниями по счётчикам
    hot_water_readings = Column(Text)   # JSON с показаниями по счётчикам
    
    is_paid = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    tenant = relationship("Tenant")

class Settings(Base):
    """Модель настроек системы"""
    __tablename__ = 'settings'
    
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow) 