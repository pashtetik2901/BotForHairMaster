from aiogram import F, Router, Bot
from aiogram.types import Message, ContentType
from aiogram.fsm.context import FSMContext
from bot.states import ConsultationStates
from bot.config import Config
import logging
from bot.keyboards import *

consultation_router = Router()

def register_handlers(dp: Router):
    dp.include_router(consultation_router)

# Обработчик отмены
@consultation_router.message(F.text == "❌ Отменить")
async def cancel_consultation(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()
    await message.answer(
        "Действие отменено",
        reply_markup=get_main_menu_keyboard()
    )

@consultation_router.message(F.text == "📝 Заявка на консультацию")
async def start_consultation(message: Message, state: FSMContext):
    await message.answer(
        "Для консультации нам нужно фото ваших волос.\n\n"
        "Пожалуйста, отправьте фото волос во всю длину со спины при дневном свете.",
        reply_markup=cancel_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_photo)


@consultation_router.message(ConsultationStates.waiting_for_photo, F.photo)
async def process_hair_photo(message: Message, state: FSMContext, bot: Bot):
    # Сохраняем фото самого большого размера
    photo = message.photo[-1]
    await state.update_data(photo_file_id=photo.file_id)

    await message.answer(
        "Спасибо за фото! Теперь ответьте на несколько вопросов:\n\n"
        "1. Делали раньше завивку?",
        reply_markup=create_yes_no_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_perm)


@consultation_router.message(ConsultationStates.waiting_for_photo)
async def wrong_photo_input(message: Message):
    await message.answer("Пожалуйста, отправьте фото ваших волос для продолжения.")


@consultation_router.message(ConsultationStates.waiting_for_perm, F.text.in_(["Да", "Нет"]))
async def process_perm_answer(message: Message, state: FSMContext):
    await state.update_data(perm=message.text)
    await message.answer(
        "2. Если волосы окрашиваете, то чем и как часто?",
        reply_markup=cancel_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_color)


@consultation_router.message(ConsultationStates.waiting_for_perm)
async def wrong_perm_answer(message: Message):
    await message.answer("Пожалуйста, выберите ответ с помощью кнопок.")


@consultation_router.message(ConsultationStates.waiting_for_color)
async def process_color_answer(message: Message, state: FSMContext):
    await state.update_data(color=message.text)
    await message.answer(
        "3. Делали ли когда-нибудь ботокс/кератин/нанопластику?",
        reply_markup=create_yes_no_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_treatment)


@consultation_router.message(ConsultationStates.waiting_for_treatment, F.text.in_(["Да", "Нет"]))
async def process_treatment_answer(message: Message, state: FSMContext):
    await state.update_data(treatment=message.text)
    await message.answer(
        "4. Какой хотите результат? Опишите подробно.",
        reply_markup=cancel_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_result)


@consultation_router.message(ConsultationStates.waiting_for_treatment)
async def wrong_treatment_answer(message: Message):
    await message.answer("Пожалуйста, выберите ответ с помощью кнопок.")


@consultation_router.message(ConsultationStates.waiting_for_result)
async def process_result_answer(message: Message, state: FSMContext):
    await state.update_data(result=message.text)
    await message.answer(
        "Пожалуйста, укажите ваш номер телефона для связи.\n"
        "Можете отправить его в любом формате или нажать кнопку ниже:",
        reply_markup=get_phone_keyboard()
    )
    await state.set_state(ConsultationStates.waiting_for_phone)


@consultation_router.message(ConsultationStates.waiting_for_phone, F.content_type.in_({ContentType.TEXT, ContentType.CONTACT}))
async def process_phone_answer(message: Message, state: FSMContext, bot: Bot):
    # Получаем номер телефона из контакта или текста
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text

    await state.update_data(phone=phone)
    user_data = await state.get_data()

    # Формируем сообщение для администратора
    user_reference = f"@{message.from_user.username}" if message.from_user.username \
        else f"{message.from_user.full_name} (<a href='tg://user?id={message.from_user.id}'>написать</a>, ID: user_{message.from_user.id})"

    manager_message = (
        f"📝 Новая заявка на консультацию от {user_reference}\n"
        f"📞 Телефон: {phone}\n\n"
        f"1. Делали завивку: {user_data['perm']}\n"
        f"2. Окрашивание: {user_data['color']}\n"
        f"3. Ботокс/кератин/нанопластика: {user_data['treatment']}\n"
        f"4. Желаемый результат: {user_data['result']}"
    )

    success = False
    try:
        # Отправляем фото с подписью без Markdown
        for admin_id in Config.ADMIN_IDS:
            try:
                await bot.send_photo(
                    chat_id=admin_id,
                    photo=user_data['photo_file_id'],
                    caption=manager_message,
                    parse_mode="HTML"
                )
                success = True  # Если хотя бы одна отправка успешна
            except Exception as e:
                logging.error(f"Ошибка при отправке фото администратору {admin_id}: {e}")

        if success:
            await message.answer(
                "Спасибо! Ваша заявка отправлена мастеру. "
                "Мы свяжемся с вами для уточнения деталей.",
                reply_markup=get_main_menu_keyboard()
            )
        else:
            await message.answer(
                "❌ Не удалось отправить заявку мастеру. "
                "Пожалуйста, попробуйте позже или свяжитесь с нами другим способом.",
                reply_markup=get_main_menu_keyboard()
            )

    except Exception as e:
        logging.error(f"Ошибка при отправке заявки мастеру: {e}")
        await message.answer(
            "❌ Произошла ошибка при отправке заявки. Пожалуйста, попробуйте позже.",
            reply_markup=get_main_menu_keyboard()
        )

    await state.clear()


@consultation_router.message(ConsultationStates.waiting_for_phone)
async def wrong_phone_input(message: Message):
    await message.answer(
        "Пожалуйста, укажите номер телефона для связи. "
        "Можете отправить его в любом формате или нажать кнопку 'Отправить телефон'.",
        reply_markup=get_phone_keyboard()
    )


