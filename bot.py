import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from database import init_database

from handlers.menu import router as menu_router
from handlers.create_post import router as create_post_router
from handlers.subscription import router as subscription_router
from handlers.start import router as start_router
from handlers.admin import router as admin_router
from handlers.admin_users import router as admin_users_router
from handlers.forward import router as forward_router
from middlewares.subscription import SubscriptionMiddleware
from middlewares.blocked import BlockedUserMiddleware

async def main():

    init_database()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )

    dp = Dispatcher()

    dp.message.outer_middleware(BlockedUserMiddleware())
    dp.callback_query.outer_middleware(BlockedUserMiddleware())
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())

    dp.include_router(subscription_router)
    dp.include_router(start_router)
    dp.include_router(admin_router)
    dp.include_router(admin_users_router)
    dp.include_router(forward_router)
    dp.include_router(menu_router)
    dp.include_router(create_post_router)

    print("================================")
    print("   eFootball Shop Bot")
    print("================================")

    print("🤖 Bot ishga tushdi...")

    try:
        await dp.start_polling(bot)

    finally:
        await bot.session.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
