from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def get_main_menu_keyboard():
    buttons = [
        [KeyboardButton(text="👩‍🎨 О мастере")],
        [KeyboardButton(text="📸 Примеры работ"), KeyboardButton(text="💵 Стоимость услуг")],
        [KeyboardButton(text="📝 Заявка на консультацию"), KeyboardButton(text="👩‍💼 Связь с мастером")],
        [KeyboardButton(text="💇‍♀️ Что такое биозавивка?"), KeyboardButton(text="✨ Что такое реконструкция волос?")],
        [KeyboardButton(text="ℹ️ О боте")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def create_yes_no_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="Да")
    builder.button(text="Нет")
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)

def cancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отменить")]],
        resize_keyboard=True
    )


def get_phone_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить телефон", request_contact=True)],
            [KeyboardButton(text="❌ Отменить")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )