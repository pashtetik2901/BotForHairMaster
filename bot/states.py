from aiogram.fsm.state import StatesGroup, State


# Определяем класс состояний
class ConsultationStates(StatesGroup):
    waiting_for_photo = State()
    waiting_for_perm = State()
    waiting_for_color = State()
    waiting_for_treatment = State()
    waiting_for_result = State()
    waiting_for_phone = State()