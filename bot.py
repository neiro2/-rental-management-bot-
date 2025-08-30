import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from datetime import datetime
import json
import os

from config import Config
from database.excel_database import excel_db
from services import (
    TenantService, OfficeService, MeterService, ReadingService, 
    CalculationService, ReportService
)

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, Config.LOG_LEVEL)
)
logger = logging.getLogger(__name__)

class RentalBot:
    """Telegram-бот для управления арендой и коммунальными платежами"""
    
    def __init__(self):
        self.application = None
        self.user_states = {}  # Состояния пользователей для FSM
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user_id = update.effective_user.id
        
        if user_id != Config.ADMIN_USER_ID:
            await update.message.reply_text(
                "⛔ У вас нет доступа к этому боту.\n"
                "Обратитесь к администратору для получения доступа."
            )
            return
        
        await self.show_main_menu(update, context)
    
    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать главное меню"""
        keyboard = [
            [InlineKeyboardButton("📌 Управление арендаторами", callback_data="tenants")],
            [InlineKeyboardButton("🏢 Кабинеты и счётчики", callback_data="offices")],
            [InlineKeyboardButton("📊 Внести общие показания", callback_data="common_readings")],
            [InlineKeyboardButton("📝 Внести показания арендатора", callback_data="tenant_readings")],
            [InlineKeyboardButton("📋 Сформировать отчёт", callback_data="reports")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                "🏠 *Главное меню*\n\nВыберите действие:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                "🏠 *Главное меню*\n\nВыберите действие:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик callback-запросов"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "main_menu":
            await self.show_main_menu(update, context)
        elif data == "tenants":
            await self.show_tenants_menu(update, context)
        elif data == "offices":
            await self.show_offices_menu(update, context)
        elif data == "common_readings":
            await self.show_common_readings_menu(update, context)
        elif data == "tenant_readings":
            await self.show_tenant_readings_menu(update, context)
        elif data == "reports":
            await self.show_reports_menu(update, context)
        elif data.startswith("tenant_"):
            await self.handle_tenant_callback(update, context, data)
        elif data.startswith("office_"):
            await self.handle_office_callback(update, context, data)
        elif data.startswith("meter_"):
            await self.handle_meter_callback(update, context, data)
        elif data.startswith("reading_"):
            await self.handle_reading_callback(update, context, data)
        elif data.startswith("report_"):
            await self.handle_report_callback(update, context, data)
    
    async def show_tenants_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню управления арендаторами"""
        keyboard = [
            [InlineKeyboardButton("➕ Добавить арендатора", callback_data="tenant_add")],
            [InlineKeyboardButton("📋 Список арендаторов", callback_data="tenant_list")],
            [InlineKeyboardButton("✏️ Редактировать арендатора", callback_data="tenant_edit")],
            [InlineKeyboardButton("❌ Удалить арендатора", callback_data="tenant_delete")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "📌 *Управление арендаторами*\n\nВыберите действие:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_offices_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню управления кабинетами"""
        keyboard = [
            [InlineKeyboardButton("➕ Добавить кабинет", callback_data="office_add")],
            [InlineKeyboardButton("📋 Список кабинетов", callback_data="office_list")],
            [InlineKeyboardButton("🔧 Управление счётчиками", callback_data="meters_manage")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "🏢 *Кабинеты и счётчики*\n\nВыберите действие:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_common_readings_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню общих показаний"""
        keyboard = [
            [InlineKeyboardButton("⚡ Электричество", callback_data="reading_common_electricity")],
            [InlineKeyboardButton("💧 Холодная вода", callback_data="reading_common_cold_water")],
            [InlineKeyboardButton("🔥 Горячая вода", callback_data="reading_common_hot_water")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "📊 *Внесение общих показаний*\n\nВыберите тип счётчика:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_tenant_readings_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню показаний арендаторов"""
        tenants = TenantService.get_all_tenants_with_offices()
        
        if not tenants:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "📝 *Показания арендаторов*\n\nНет активных арендаторов.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        keyboard = []
        for tenant in tenants:
            office_name = tenant.office.name if tenant.office else "Без кабинета"
            keyboard.append([
                InlineKeyboardButton(
                    f"{tenant.full_name} ({office_name})", 
                    callback_data=f"reading_tenant_{tenant.id}"
                )
            ])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "📝 *Показания арендаторов*\n\nВыберите арендатора:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_reports_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню отчётов"""
        keyboard = [
            [InlineKeyboardButton("📊 Excel отчёт", callback_data="report_excel")],
            [InlineKeyboardButton("📄 PDF отчёт", callback_data="report_pdf")],
            [InlineKeyboardButton("📈 Сводка", callback_data="report_summary")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "📋 *Формирование отчётов*\n\nВыберите тип отчёта:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def handle_tenant_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Обработчик callback-запросов для арендаторов"""
        action = data.split("_")[1]
        
        if action == "add":
            await self.start_tenant_add(update, context)
        elif action == "list":
            await self.show_tenants_list(update, context)
        elif action == "edit":
            await self.start_tenant_edit(update, context)
        elif action == "delete":
            await self.start_tenant_delete(update, context)
    
    async def handle_office_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Обработчик callback-запросов для кабинетов"""
        action = data.split("_")[1]
        
        if action == "add":
            await self.start_office_add(update, context)
        elif action == "list":
            await self.show_offices_list(update, context)
    
    async def handle_meter_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Обработчик callback-запросов для счётчиков"""
        action = data.split("_")[1]
        
        if action == "manage":
            await self.show_meters_menu(update, context)
    
    async def handle_reading_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Обработчик callback-запросов для показаний"""
        parts = data.split("_")
        reading_type = parts[1]  # common или tenant
        
        if reading_type == "common":
            meter_type = parts[2]
            await self.start_common_reading_add(update, context, meter_type)
        elif reading_type == "tenant":
            tenant_id = int(parts[2])
            await self.start_tenant_reading_add(update, context, tenant_id)
    
    async def handle_report_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        """Обработчик callback-запросов для отчётов"""
        report_type = data.split("_")[1]
        
        if report_type == "excel":
            await self.start_excel_report(update, context)
        elif report_type == "pdf":
            await self.start_pdf_report(update, context)
        elif report_type == "summary":
            await self.show_report_summary(update, context)
    
    async def start_tenant_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать процесс добавления арендатора"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'adding_tenant',
            'step': 'name',
            'data': {}
        }
        
        await update.callback_query.edit_message_text(
            "➕ *Добавление арендатора*\n\nВведите ФИО арендатора:",
            parse_mode='Markdown'
        )
    
    async def show_tenants_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать список арендаторов"""
        tenants = TenantService.get_all_tenants_with_offices()
        
        if not tenants:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="tenants")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "📋 *Список арендаторов*\n\nНет активных арендаторов.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        text = "📋 *Список арендаторов:*\n\n"
        for tenant in tenants:
            office_name = tenant.office.name if tenant.office else "Без кабинета"
            text += f"• *{tenant.full_name}*\n"
            text += f"  Кабинет: {office_name}\n"
            text += f"  Аренда: {tenant.rent_amount:.2f} руб.\n"
            if tenant.phone:
                text += f"  Телефон: {tenant.phone}\n"
            text += "\n"
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="tenants")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def start_office_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать процесс добавления кабинета"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'adding_office',
            'step': 'name',
            'data': {}
        }
        
        await update.callback_query.edit_message_text(
            "➕ *Добавление кабинета*\n\nВведите название кабинета:",
            parse_mode='Markdown'
        )
    
    async def show_offices_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать список кабинетов"""
        offices = OfficeService.get_all_offices()
        
        if not offices:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="offices")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "📋 *Список кабинетов*\n\nНет активных кабинетов.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        text = "📋 *Список кабинетов:*\n\n"
        for office in offices:
            text += f"• *{office.name}*\n"
            if office.area:
                text += f"  Площадь: {office.area} м²\n"
            text += "\n"
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="offices")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_meters_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню управления счётчиками"""
        keyboard = [
            [InlineKeyboardButton("➕ Добавить счётчик", callback_data="meter_add")],
            [InlineKeyboardButton("📋 Список счётчиков", callback_data="meter_list")],
            [InlineKeyboardButton("🔙 Назад", callback_data="offices")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "🔧 *Управление счётчиками*\n\nВыберите действие:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def start_common_reading_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE, meter_type: str):
        """Начать процесс добавления общих показаний"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'adding_common_reading',
            'step': 'select_meter',
            'data': {'meter_type': meter_type}
        }
        
        # Получаем счётчики данного типа
        meters = MeterService.get_meters_by_type(meter_type, is_common=True)
        
        if not meters:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="common_readings")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                f"📊 *Общие показания*\n\nНет счётчиков типа '{MeterService.get_meter_type_name(meter_type)}'.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        keyboard = []
        for meter in meters:
            keyboard.append([
                InlineKeyboardButton(meter.name, callback_data=f"meter_select_{meter.id}")
            ])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="common_readings")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f"📊 *Общие показания - {MeterService.get_meter_type_name(meter_type)}*\n\nВыберите счётчик:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def start_tenant_reading_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE, tenant_id: int):
        """Начать процесс добавления показаний арендатора"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'adding_tenant_reading',
            'step': 'select_meter',
            'data': {'tenant_id': tenant_id}
        }
        
        tenant = TenantService.get_tenant(tenant_id)
        if not tenant or not tenant.office:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="tenant_readings")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "📝 *Показания арендатора*\n\nАрендатор не привязан к кабинету.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        # Получаем счётчики кабинета
        meters = MeterService.get_meters_by_office(tenant.office.id)
        
        if not meters:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="tenant_readings")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                f"📝 *Показания арендатора*\n\nУ кабинета {tenant.office.name} нет счётчиков.",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
        
        keyboard = []
        for meter in meters:
            keyboard.append([
                InlineKeyboardButton(
                    f"{meter.name} ({MeterService.get_meter_type_name(meter.meter_type)})", 
                    callback_data=f"meter_select_{meter.id}"
                )
            ])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="tenant_readings")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f"📝 *Показания арендатора - {tenant.full_name}*\n\nВыберите счётчик:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def start_excel_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать процесс создания Excel отчёта"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'creating_excel_report',
            'step': 'period',
            'data': {}
        }
        
        await update.callback_query.edit_message_text(
            "📊 *Создание Excel отчёта*\n\nВведите период в формате ММ/ГГГГ (например: 12/2024):",
            parse_mode='Markdown'
        )
    
    async def start_pdf_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать процесс создания PDF отчёта"""
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            'state': 'creating_pdf_report',
            'step': 'period',
            'data': {}
        }
        
        await update.callback_query.edit_message_text(
            "📄 *Создание PDF отчёта*\n\nВведите период в формате ММ/ГГГГ (например: 12/2024):",
            parse_mode='Markdown'
        )
    
    async def show_report_summary(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать сводку отчётов"""
        # Получаем текущий месяц и год
        now = datetime.now()
        current_month = now.month
        current_year = now.year
        
        summary = ReportService.get_report_summary(current_month, current_year)
        
        text = f"📈 *Сводка за {summary['period']}*\n\n"
        text += f"Арендаторов: {summary['total_tenants']}\n"
        text += f"Общая сумма: {summary['total_amount']:.2f} руб.\n"
        text += f"Оплачено: {summary['paid_amount']:.2f} руб.\n"
        text += f"Не оплачено: {summary['unpaid_amount']:.2f} руб.\n"
        text += f"Процент оплаты: {summary['payment_percentage']:.1f}%\n"
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="reports")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        user_id = update.effective_user.id
        
        if user_id != Config.ADMIN_USER_ID:
            return
        
        if user_id not in self.user_states:
            await update.message.reply_text(
                "Используйте меню для навигации или команду /start для возврата в главное меню."
            )
            return
        
        state = self.user_states[user_id]
        text = update.message.text
        
        try:
            if state['state'] == 'adding_tenant':
                await self.handle_tenant_add_step(update, context, state, text)
            elif state['state'] == 'adding_office':
                await self.handle_office_add_step(update, context, state, text)
            elif state['state'] == 'adding_common_reading':
                await self.handle_common_reading_step(update, context, state, text)
            elif state['state'] == 'adding_tenant_reading':
                await self.handle_tenant_reading_step(update, context, state, text)
            elif state['state'] == 'creating_excel_report':
                await self.handle_excel_report_step(update, context, state, text)
            elif state['state'] == 'creating_pdf_report':
                await self.handle_pdf_report_step(update, context, state, text)
        except Exception as e:
            logger.error(f"Ошибка обработки сообщения: {e}")
            await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")
            del self.user_states[user_id]
            await self.show_main_menu(update, context)
    
    async def handle_tenant_add_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов добавления арендатора"""
        step = state['step']
        
        if step == 'name':
            state['data']['name'] = text
            state['step'] = 'office'
            
            # Показываем список кабинетов
            offices = OfficeService.get_all_offices()
            keyboard = []
            for office in offices:
                keyboard.append([
                    InlineKeyboardButton(office.name, callback_data=f"office_select_{office.id}")
                ])
            
            keyboard.append([InlineKeyboardButton("🔙 Отмена", callback_data="tenants")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "Выберите кабинет:",
                reply_markup=reply_markup
            )
    
    async def handle_office_add_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов добавления кабинета"""
        step = state['step']
        
        if step == 'name':
            try:
                office = OfficeService.create_office(text)
                await update.message.reply_text(
                    f"✅ Кабинет '{office.name}' успешно добавлен!"
                )
                del self.user_states[update.effective_user.id]
                await self.show_offices_menu(update, context)
            except Exception as e:
                await update.message.reply_text(f"❌ Ошибка: {str(e)}")
                del self.user_states[update.effective_user.id]
    
    async def handle_common_reading_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов добавления общих показаний"""
        step = state['step']
        
        if step == 'value':
            try:
                value = float(text)
                meter_id = state['data']['meter_id']
                period_month = state['data']['period_month']
                period_year = state['data']['period_year']
                
                reading = ReadingService.add_reading(
                    meter_id=meter_id,
                    reading_value=value,
                    reading_date=datetime.now(),
                    period_month=period_month,
                    period_year=period_year,
                    is_common=True
                )
                
                await update.message.reply_text(
                    f"✅ Показания успешно добавлены: {value}"
                )
                del self.user_states[update.effective_user.id]
                await self.show_common_readings_menu(update, context)
            except Exception as e:
                await update.message.reply_text(f"❌ Ошибка: {str(e)}")
                del self.user_states[update.effective_user.id]
    
    async def handle_tenant_reading_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов добавления показаний арендатора"""
        step = state['step']
        
        if step == 'value':
            try:
                value = float(text)
                meter_id = state['data']['meter_id']
                tenant_id = state['data']['tenant_id']
                period_month = state['data']['period_month']
                period_year = state['data']['period_year']
                
                reading = ReadingService.add_reading(
                    meter_id=meter_id,
                    reading_value=value,
                    reading_date=datetime.now(),
                    period_month=period_month,
                    period_year=period_year,
                    tenant_id=tenant_id,
                    is_common=False
                )
                
                await update.message.reply_text(
                    f"✅ Показания успешно добавлены: {value}"
                )
                del self.user_states[update.effective_user.id]
                await self.show_tenant_readings_menu(update, context)
            except Exception as e:
                await update.message.reply_text(f"❌ Ошибка: {str(e)}")
                del self.user_states[update.effective_user.id]
    
    async def handle_excel_report_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов создания Excel отчёта"""
        try:
            # Парсим период
            parts = text.split('/')
            if len(parts) != 2:
                await update.message.reply_text("❌ Неверный формат. Используйте ММ/ГГГГ")
                return
            
            period_month = int(parts[0])
            period_year = int(parts[1])
            
            if not (1 <= period_month <= 12):
                await update.message.reply_text("❌ Месяц должен быть от 1 до 12")
                return
            
            # Создаём отчёт
            file_path = ReportService.generate_excel_report(period_month, period_year)
            
            # Отправляем файл
            with open(file_path, 'rb') as file:
                await update.message.reply_document(
                    document=file,
                    filename=f"report_{period_month}_{period_year}.xlsx",
                    caption=f"📊 Excel отчёт за {period_month}/{period_year}"
                )
            
            # Удаляем временный файл
            os.remove(file_path)
            
            del self.user_states[update.effective_user.id]
            await self.show_reports_menu(update, context)
            
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {str(e)}")
            del self.user_states[update.effective_user.id]
    
    async def handle_pdf_report_step(self, update: Update, context: ContextTypes.DEFAULT_TYPE, state: dict, text: str):
        """Обработка шагов создания PDF отчёта"""
        try:
            # Парсим период
            parts = text.split('/')
            if len(parts) != 2:
                await update.message.reply_text("❌ Неверный формат. Используйте ММ/ГГГГ")
                return
            
            period_month = int(parts[0])
            period_year = int(parts[1])
            
            if not (1 <= period_month <= 12):
                await update.message.reply_text("❌ Месяц должен быть от 1 до 12")
                return
            
            # Создаём отчёт
            file_path = ReportService.generate_pdf_report(period_month, period_year)
            
            # Отправляем файл
            with open(file_path, 'rb') as file:
                await update.message.reply_document(
                    document=file,
                    filename=f"report_{period_month}_{period_year}.pdf",
                    caption=f"📄 PDF отчёт за {period_month}/{period_year}"
                )
            
            # Удаляем временный файл
            os.remove(file_path)
            
            del self.user_states[update.effective_user.id]
            await self.show_reports_menu(update, context)
            
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {str(e)}")
            del self.user_states[update.effective_user.id]
    
    def run(self):
        """Запуск бота"""
        try:
            # Создаём приложение
            self.application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
            
            # Добавляем обработчики
            self.application.add_handler(CommandHandler("start", self.start))
            self.application.add_handler(CallbackQueryHandler(self.handle_callback))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            
            # Запускаем бота
            logger.info("Бот запущен")
            self.application.run_polling()
            
        except Exception as e:
            logger.error(f"Ошибка запуска бота: {e}")
            raise

def main():
    """Главная функция"""
    try:
        # Проверяем конфигурацию
        Config.validate()
        
        # Инициализируем базу данных
        db_manager.create_tables()
        
        # Создаём и запускаем бота
        bot = RentalBot()
        bot.run()
        
    except Exception as e:
        logger.error(f"Ошибка запуска приложения: {e}")
        raise

if __name__ == "__main__":
    main() 