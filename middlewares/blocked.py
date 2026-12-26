from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from config import ADMIN_IDS
from database import is_user_blocked


class BlockedUserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if user and user.id not in ADMIN_IDS and is_user_blocked(user.id):
            text = "🚫 Sizning botdan foydalanishingiz bloklangan. Admin bilan bog'laning."
            if isinstance(event, CallbackQuery):
                await event.answer(text, show_alert=True)
            elif isinstance(event, Message):
                await event.answer(text)
            return
        return await handler(event, data)
