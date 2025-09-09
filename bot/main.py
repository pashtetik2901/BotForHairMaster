import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from bot.handlers import setup_handlers
from bot.config import Config
from bot.logger import log_system_event, LogTypesEnum
from bot.scheduler import scheduler

from bot.handlers import routers


async def main():
    try:
        bot = Bot(token=Config.BOT_TOKEN)
        dp = Dispatcher(bot=bot, storage=MemoryStorage())

        log_system_event(LogTypesEnum.INFO, "Bot initialized")

        # Setup all handlers
        # setup_handlers(dp)
        # log_system_event(LogTypesEnum.INFO, "Router included")

        for router in routers:
            dp.include_router(router)
            log_system_event(LogTypesEnum.INFO, f'Router - {router}, connected')

        await scheduler.start()
        log_system_event(LogTypesEnum.INFO, "Scheduler started")

        await bot.delete_webhook(drop_pending_updates=True)
        log_system_event(LogTypesEnum.INFO, "Starting polling...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

    except Exception as error:
        log_system_event(LogTypesEnum.ERROR, f"Bot error: {error}")
        raise

    finally:
        log_system_event(LogTypesEnum.INFO, "Shutting down the bot...")
        try:
            if hasattr(dp, '_polling') and dp._polling:
                await dp.stop_polling()
                log_system_event(LogTypesEnum.INFO, "Polling stopped")
        except Exception as e:
            log_system_event(LogTypesEnum.ERROR, f"Error stopping polling: {e}")
        await scheduler.shutdown()
        if bot.session and not bot.session.closed:
            await bot.session.close()
        log_system_event(LogTypesEnum.INFO, "Bot session closed")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log_system_event(LogTypesEnum.INFO, "Bot stopped by user")
    except Exception as error:
        log_system_event(LogTypesEnum.ERROR, f"Unexpected error: {error}")