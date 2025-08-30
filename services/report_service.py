import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
import json
import logging
from io import BytesIO
import os

from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

from database.models import Tenant, Calculation, MeterReading, Meter
from services.calculation_service import CalculationService
from services.tenant_service import TenantService
from services.reading_service import ReadingService

logger = logging.getLogger(__name__)

class ReportService:
    """Сервис для генерации отчётов"""
    
    @staticmethod
    def generate_excel_report(period_month: int, period_year: int, 
                            file_path: str = None) -> str:
        """Генерация Excel отчёта за период"""
        try:
            # Получаем все расчёты за период
            calculations = CalculationService.get_period_calculations(period_month, period_year)
            
            if not calculations:
                raise ValueError(f"Нет данных для отчёта за {period_month}/{period_year}")
            
            # Подготавливаем данные для Excel
            report_data = []
            
            for calc in calculations:
                tenant = TenantService.get_tenant_with_office(calc.tenant_id)
                if not tenant:
                    continue
                
                # Парсим показания воды
                cold_water_readings = json.loads(calc.cold_water_readings) if calc.cold_water_readings else {}
                hot_water_readings = json.loads(calc.hot_water_readings) if calc.hot_water_readings else {}
                
                row = {
                    'ФИО арендатора': tenant.full_name,
                    'Кабинет': tenant.office.name if tenant.office else '',
                    'Аренда': calc.rent_amount,
                    'Электричество (кВт*ч)': calc.electricity_reading,
                    'Электричество (руб)': calc.electricity_amount,
                    'Холодная вода (м³)': sum(cold_water_readings.values()),
                    'Холодная вода (руб)': calc.cold_water_amount,
                    'Горячая вода (м³)': sum(hot_water_readings.values()),
                    'Горячая вода (руб)': calc.hot_water_amount,
                    'МОП (руб)': calc.mop_amount,
                    'Итого (руб)': calc.total_amount,
                    'Статус оплаты': 'Оплачено' if calc.is_paid else 'Не оплачено'
                }
                report_data.append(row)
            
            # Создаём DataFrame
            df = pd.DataFrame(report_data)
            
            # Генерируем имя файла
            if not file_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = f"report_{period_month}_{period_year}_{timestamp}.xlsx"
            
            # Создаём Excel файл
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # Основной лист с данными
                df.to_excel(writer, sheet_name='Отчёт', index=False)
                
                # Лист с итогами
                summary_data = {
                    'Показатель': [
                        'Общая сумма аренды',
                        'Общая сумма за электричество',
                        'Общая сумма за холодную воду',
                        'Общая сумма за горячую воду',
                        'Общая сумма МОП',
                        'ИТОГО'
                    ],
                    'Сумма (руб)': [
                        df['Аренда'].sum(),
                        df['Электричество (руб)'].sum(),
                        df['Холодная вода (руб)'].sum(),
                        df['Горячая вода (руб)'].sum(),
                        df['МОП (руб)'].sum(),
                        df['Итого (руб)'].sum()
                    ]
                }
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Итоги', index=False)
                
                # Лист с общими показаниями
                common_readings = ReadingService.get_common_readings(period_month, period_year)
                common_data = []
                
                for reading in common_readings:
                    meter = reading.meter
                    consumption = ReadingService.get_consumption(
                        meter.id, period_month, period_year
                    )
                    
                    common_data.append({
                        'Тип счётчика': meter.meter_type,
                        'Название': meter.name,
                        'Показания': reading.reading_value,
                        'Потребление': consumption
                    })
                
                if common_data:
                    common_df = pd.DataFrame(common_data)
                    common_df.to_excel(writer, sheet_name='Общие показания', index=False)
            
            logger.info(f"Excel отчёт создан: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Ошибка создания Excel отчёта: {e}")
            raise
    
    @staticmethod
    def generate_pdf_report(period_month: int, period_year: int, 
                          file_path: str = None) -> str:
        """Генерация PDF отчёта за период"""
        try:
            # Получаем все расчёты за период
            calculations = CalculationService.get_period_calculations(period_month, period_year)
            
            if not calculations:
                raise ValueError(f"Нет данных для отчёта за {period_month}/{period_year}")
            
            # Генерируем имя файла
            if not file_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = f"report_{period_month}_{period_year}_{timestamp}.pdf"
            
            # Создаём PDF документ
            doc = SimpleDocTemplate(file_path, pagesize=A4)
            styles = getSampleStyleSheet()
            story = []
            
            # Заголовок
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Центрирование
            )
            
            title = Paragraph(f"Отчёт по коммунальным платежам за {period_month}/{period_year}", title_style)
            story.append(title)
            story.append(Spacer(1, 20))
            
            # Подготавливаем данные для таблицы
            table_data = [['ФИО', 'Кабинет', 'Аренда', 'Электричество', 'Холодная вода', 
                          'Горячая вода', 'МОП', 'Итого', 'Статус']]
            
            total_rent = 0
            total_electricity = 0
            total_cold_water = 0
            total_hot_water = 0
            total_mop = 0
            total_sum = 0
            
            for calc in calculations:
                tenant = TenantService.get_tenant_with_office(calc.tenant_id)
                if not tenant:
                    continue
                
                office_name = tenant.office.name if tenant.office else ''
                status = 'Оплачено' if calc.is_paid else 'Не оплачено'
                
                row = [
                    tenant.full_name,
                    office_name,
                    f"{calc.rent_amount:.2f}",
                    f"{calc.electricity_amount:.2f}",
                    f"{calc.cold_water_amount:.2f}",
                    f"{calc.hot_water_amount:.2f}",
                    f"{calc.mop_amount:.2f}",
                    f"{calc.total_amount:.2f}",
                    status
                ]
                table_data.append(row)
                
                # Суммируем итоги
                total_rent += calc.rent_amount
                total_electricity += calc.electricity_amount
                total_cold_water += calc.cold_water_amount
                total_hot_water += calc.hot_water_amount
                total_mop += calc.mop_amount
                total_sum += calc.total_amount
            
            # Создаём таблицу
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (2, 1), (-2, -1), 'RIGHT'),  # Выравнивание чисел по правому краю
            ]))
            
            story.append(table)
            story.append(Spacer(1, 20))
            
            # Итоговая таблица
            summary_data = [
                ['Показатель', 'Сумма (руб)'],
                ['Общая сумма аренды', f"{total_rent:.2f}"],
                ['Общая сумма за электричество', f"{total_electricity:.2f}"],
                ['Общая сумма за холодную воду', f"{total_cold_water:.2f}"],
                ['Общая сумма за горячую воду', f"{total_hot_water:.2f}"],
                ['Общая сумма МОП', f"{total_mop:.2f}"],
                ['ИТОГО', f"{total_sum:.2f}"]
            ]
            
            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ]))
            
            story.append(summary_table)
            
            # Строим PDF
            doc.build(story)
            
            logger.info(f"PDF отчёт создан: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Ошибка создания PDF отчёта: {e}")
            raise
    
    @staticmethod
    def get_report_summary(period_month: int, period_year: int) -> Dict:
        """Получение сводки для отчёта"""
        try:
            calculations = CalculationService.get_period_calculations(period_month, period_year)
            
            if not calculations:
                return {
                    'period': f"{period_month}/{period_year}",
                    'total_tenants': 0,
                    'total_amount': 0,
                    'paid_amount': 0,
                    'unpaid_amount': 0
                }
            
            total_amount = sum(calc.total_amount for calc in calculations)
            paid_amount = sum(calc.total_amount for calc in calculations if calc.is_paid)
            unpaid_amount = total_amount - paid_amount
            
            return {
                'period': f"{period_month}/{period_year}",
                'total_tenants': len(calculations),
                'total_amount': total_amount,
                'paid_amount': paid_amount,
                'unpaid_amount': unpaid_amount,
                'payment_percentage': (paid_amount / total_amount * 100) if total_amount > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения сводки отчёта: {e}")
            raise 