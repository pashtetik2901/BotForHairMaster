from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.services.google_sheets import GoogleSheetsManager
from pathlib import Path
from bot.config import Config, BASE_DIR

service_router = Router()


def register_handlers(dp: Router):
    dp.include_router(service_router)


print(Config.GOOGLE_CREDENTIALS_FILE)


if Config.GOOGLE_CREDENTIALS_FILE is None:
    raise ValueError("Config.GOOGLE_CREDENTIALS_FILE не задан!")
else:
    creds_path = Path(BASE_DIR) / Config.GOOGLE_CREDENTIALS_FILE


# Инициализация Google Sheets
google_sheets = GoogleSheetsManager(
    # creds_file=Path(BASE_DIR) / Config.GOOGLE_CREDENTIALS_FILE,
    creds_file=creds_path,
    spreadsheet_id=Config.SPREADSHEET_ID
)
google_sheets.connect()

# Константы для пагинации
SERVICES_PER_PAGE = 5  # Количество услуг на странице
user_service_pages = {}  # Хранит состояние пагинации для каждого пользователя

user_selected_master = {}

MASTER_NAME_MAP = {
    "ekaterina": "Екатерина",
    "maria": "Мария/Юлия",
    # сюда можно добавить новых мастеров
}



class ServicePaginator:
    @staticmethod
    async def show_services_page(message: Message, user_id: int):
        master = user_selected_master.get(user_id, None)  # получаем мастера
        if not master:
            await message.answer("Пожалуйста, сначала выберите мастера.")
            return

        # Передаем мастер как лист в get_services
        services = google_sheets.get_services(sheet_name=master)

        # Далее ваш текущий код
        if not services:
            await message.answer("Список услуг пуст.")
            return

        user_service_pages[user_id] = {
            'services': services,
            'page': 0,
            'message_id': None
        }
        await ServicePaginator._update_page(message, user_id)

    @staticmethod
    async def show_service_prices(callback: CallbackQuery):
        user_id = callback.from_user.id
        master = user_selected_master.get(user_id, None)
        if not master:
            await callback.answer("Пожалуйста, сначала выберите мастера.", show_alert=True)
            return

        service_name = callback.data.split("_", 1)[1]
        prices = google_sheets.get_service_prices(
            service_name, sheet_name=master)

    @staticmethod
    async def show_services_page(message: Message, user_id: int):
        """Показывает страницу с услугами"""
        services = google_sheets.get_services()

        if not services:
            await message.answer("Список услуг пуст.")
            return

        # Сохраняем данные для пагинации
        user_service_pages[user_id] = {
            'services': services,
            'page': 0,
            'message_id': None
        }

        await ServicePaginator._update_page(message, user_id)

    @staticmethod
    async def _update_page(message: Message, user_id: int):
        """Обновляет отображение текущей страницы"""
        if user_id not in user_service_pages:
            return

        data = user_service_pages[user_id]
        services = data['services']
        page = data['page']

        total_pages = max(
            1, (len(services) + SERVICES_PER_PAGE - 1) // SERVICES_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        data['page'] = page

        start_idx = page * SERVICES_PER_PAGE
        end_idx = start_idx + SERVICES_PER_PAGE
        current_services = services[start_idx:end_idx]

        builder = InlineKeyboardBuilder()

        # Добавляем кнопки услуг вертикально (каждая в отдельном ряду)
        for service in current_services:
            builder.row(
                InlineKeyboardButton(
                    text=service,
                    callback_data=f"service_{service}"
                )
            )

        # Добавляем навигацию если страниц больше одной
        if total_pages > 1:
            navigation_buttons = [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data="prev_service_page"
                ),
                InlineKeyboardButton(
                    text=f"{page + 1}/{total_pages}",
                    callback_data="current_service_page"
                ),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data="next_service_page"
                )
            ]
            builder.row(*navigation_buttons)

        # Отправляем или обновляем сообщение
        if not data['message_id']:
            msg = await message.answer(
                "Выберите услугу:",
                reply_markup=builder.as_markup()
            )
            data['message_id'] = msg.message_id
        else:
            try:
                await message.bot.edit_message_text(
                    chat_id=user_id,
                    message_id=data['message_id'],
                    text="Выберите услугу:",
                    reply_markup=builder.as_markup()
                )
            except:
                msg = await message.answer(
                    "Выберите услугу:",
                    reply_markup=builder.as_markup()
                )
                data['message_id'] = msg.message_id

    @staticmethod
    async def handle_navigation(callback: CallbackQuery):
        """Обрабатывает навигацию по страницам услуг"""
        user_id = callback.from_user.id
        if user_id not in user_service_pages:
            await callback.answer()
            return

        data = user_service_pages[user_id]
        total_pages = max(
            1, (len(data['services']) + SERVICES_PER_PAGE - 1) // SERVICES_PER_PAGE)

        if callback.data == "prev_service_page":
            data['page'] = (data['page'] - 1) % total_pages
        elif callback.data == "next_service_page":
            data['page'] = (data['page'] + 1) % total_pages

        await ServicePaginator._update_page(callback.message, user_id)
        await callback.answer()


@service_router.message(F.text == "💵 Стоимость услуг")
async def show_services(message: Message):
    # """Обработчик кнопки стоимости услуг"""
    # await ServicePaginator.show_services_page(message, message.from_user.id)
    """Показываем выбор мастера"""
    builder = InlineKeyboardBuilder()
    builder.button(text="Екатерина", callback_data="select_master_ekaterina")
    builder.button(text="Мария/Юлия", callback_data="select_master_maria")
    await message.answer(
        "Выберите мастера:",
        reply_markup=builder.as_markup()
    )


@service_router.callback_query(F.data.startswith("select_master_"))
async def master_selected(callback: CallbackQuery):
    user_id = callback.from_user.id
    master_key = callback.data[len("select_master_"):]  # 'ekaterina' или 'maria'

    # Конвертация ключа латиницей в русское имя листа
    master_rus = MASTER_NAME_MAP.get(master_key)
    if not master_rus:
        await callback.answer("Ошибка: мастер не найден", show_alert=True)
        return

    user_selected_master[user_id] = master_rus  # сохраняем русское имя мастера

    # Теперь дальше используем русское имя, чтобы обращаться к листу
    await ServicePaginator.show_services_page(callback.message, user_id)
    await callback.answer()



@service_router.callback_query(F.data.in_(["prev_service_page", "next_service_page"]))
async def service_page_navigation(callback: CallbackQuery):
    """Обработчик навигации по страницам услуг"""
    await ServicePaginator.handle_navigation(callback)


@service_router.callback_query(F.data.startswith("service_"))
async def show_service_prices(callback: CallbackQuery):
    user_id = callback.from_user.id
    master = user_selected_master.get(user_id)
    if not master:
        await callback.answer("Пожалуйста, сначала выберите мастера.", show_alert=True)
        return

    service_name = callback.data.split("_", 1)[1]
    prices = google_sheets.get_service_prices(service_name, sheet_name=master)

    if not prices:
        await callback.answer("Услуга не найдена")
        return

    response = f"<b>{service_name}</b>\n\n"

    if "description" in prices and prices["description"]:
        response += f"✨ {prices['description']}\n\n"

    if "single_price" in prices:
        response += f"Цена: {prices['single_price']} ₽"
    else:
        response += "\n".join([f"{length}: {price} ₽"
                              for length, price in prices.items()
                              if length != "description"])

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад к списку", callback_data="back_to_services")

    await callback.message.edit_text(
        response,
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@service_router.callback_query(F.data == "back_to_services")
async def back_to_services(callback: CallbackQuery):
    """Возвращает пользователя к списку услуг"""
    user_id = callback.from_user.id
    if user_id in user_service_pages:
        await ServicePaginator._update_page(callback.message, user_id)
    else:
        await show_services(callback.message)
    await callback.answer()
