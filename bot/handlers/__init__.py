import importlib
import os

from aiogram import Router

from bot.handlers.consultation_handlers import consultation_router
from bot.handlers.services_handlers import service_router
from bot.handlers.start_handlers import start_router

routers = [
    consultation_router,
    start_router,
    service_router
]


def setup_handlers(dp: Router):
    handlers_dir = os.path.dirname(__file__)
    for file in os.listdir(handlers_dir):
        if file.endswith("_handler.py") or file.endswith("_handlers.py"):
            module_name = file[:-3]  # Убираем ".py"
            module = importlib.import_module(f"bot.handlers.{module_name}")
            if hasattr(module, "register_handlers"):
                module.register_handlers(dp)