from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from config import ADMIN_IDS


def main_menu(user_id: int | None = None):
    rows = [
        [KeyboardButton(text="📢 E'lon joylash")],
        [KeyboardButton(text="📂 E'lonlarim")],
        [KeyboardButton(text="👨‍💼 Admin")],
    ]
    if user_id in ADMIN_IDS:
        rows.append([KeyboardButton(text="🛡 Admin panel")])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True
    )


def post_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🛒 Olish uchun"),
                KeyboardButton(text="💰 Sotish uchun")
            ],
            [KeyboardButton(text="🔙 Orqaga")]
        ],
        resize_keyboard=True
    )


def exchange_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="✅ Bor"),
                KeyboardButton(text="❌ Yo'q")
            ]
        ],
        resize_keyboard=True
    )


def account_status_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Ikkalasi ham ulangan")],
            [KeyboardButton(text="❌ Ikkalasi ham ulanmagan")],
            [KeyboardButton(text="⚡ Bittasi ulangan")]
        ],
        resize_keyboard=True
    )


def yes_no_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="✅ Ulangan"),
                KeyboardButton(text="❌ Ulanmagan")
            ]
        ],
        resize_keyboard=True
    )


def photo_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➡️ Keyingisi")],
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True
    )


def confirm_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="✅ Adminga yuborish"),
                KeyboardButton(text="❌ Bekor qilish")
            ]
        ],
        resize_keyboard=True
    )
