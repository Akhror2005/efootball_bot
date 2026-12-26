from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import ADMIN_IDS
from database import find_managed_user, get_managed_user, list_managed_users, set_user_blocked

router = Router()
PAGE_SIZE = 8


class AdminUserStates(StatesGroup):
    search = State()


def keyboard(*rows):
    return InlineKeyboardMarkup(inline_keyboard=list(rows))


def button(text: str, data: str):
    return InlineKeyboardButton(text=text, callback_data=data)


def panel_keyboard():
    return keyboard([button("🚫 Foydalanuvchini bloklash", "au:list:0")])


def user_label(user: dict) -> str:
    return (
        f"@{user['username']}" if user.get("username")
        else user.get("first_name") or str(user["telegram_id"])
    )


def user_details(user: dict) -> str:
    status = "🚫 Bloklangan" if user["is_blocked"] else "✅ Faol"
    return (
        f"👤 <b>{escape(user_label(user))}</b>\n"
        f"🆔 <code>{user['telegram_id']}</code>\n{status}"
    )


def user_keyboard(user: dict):
    uid = user["telegram_id"]
    rows = []
    if uid not in ADMIN_IDS:
        if user["is_blocked"]:
            rows.append([button("✅ Blokdan chiqarish", f"au:unblock:{uid}")])
        else:
            rows.append([button("🚫 Bloklash", f"au:block:{uid}")])
    rows.append([button("↩️ Ro'yxatga qaytish", "au:list:0")])
    return keyboard(*rows)


@router.message(Command("admin"))
@router.message(F.text == "🛡 Admin panel")
async def admin_panel(message: Message, state: FSMContext):
    if not message.from_user or message.from_user.id not in ADMIN_IDS or message.chat.type != "private":
        return
    await state.clear()
    await message.answer("🛡 <b>Admin panel</b>", reply_markup=panel_keyboard())


def users_page(page: int):
    users, total = list_managed_users(page, PAGE_SIZE)
    rows = [
        [button(
            f"{'🚫' if user['is_blocked'] else '✅'} {user_label(user)[:35]} · {user['telegram_id']}",
            f"au:user:{user['telegram_id']}"
        )]
        for user in users
    ]
    nav = []
    if page > 0:
        nav.append(button("⬅️", f"au:list:{page - 1}"))
    if (page + 1) * PAGE_SIZE < total:
        nav.append(button("➡️", f"au:list:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([button("🔍 ID yoki username orqali qidirish", "au:search")])
    rows.append([button("↩️ Admin panel", "au:home")])
    return f"👥 <b>Foydalanuvchilar</b> · {total} ta\nSahifa {page + 1}", keyboard(*rows)


@router.callback_query(F.data.startswith("au:"))
async def manage_users(callback: CallbackQuery, state: FSMContext):
    if (
        callback.from_user.id not in ADMIN_IDS
        or not callback.message
        or callback.message.chat.type != "private"
    ):
        await callback.answer("Bu bo'lim faqat admin uchun.", show_alert=True)
        return

    parts = callback.data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action == "home":
        await state.clear()
        await callback.answer()
        await callback.message.edit_text("🛡 <b>Admin panel</b>", reply_markup=panel_keyboard())
        return
    if action == "search":
        await state.set_state(AdminUserStates.search)
        await callback.answer()
        await callback.message.answer(
            "🔍 Foydalanuvchining Telegram ID yoki @username'ini yuboring.",
            reply_markup=keyboard([button("❌ Bekor qilish", "au:cancel")]),
        )
        return
    if action == "cancel":
        await state.clear()
        await callback.answer()
        text, markup = users_page(0)
        await callback.message.edit_text(text, reply_markup=markup)
        return
    if len(parts) != 3 or not parts[2].isdigit() or len(parts[2]) > 19:
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return
    value = int(parts[2])
    if action == "list":
        await state.clear()
        _, total = list_managed_users(0, 1)
        page = min(value, max(0, (total - 1) // PAGE_SIZE))
        text, markup = users_page(page)
        await callback.answer()
        await callback.message.edit_text(text, reply_markup=markup)
        return
    if action not in {"user", "block", "confirm", "unblock"} or not 0 < value <= 2**63 - 1:
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return
    user = get_managed_user(value)
    if not user:
        user = {"telegram_id": value, "username": None, "first_name": None, "is_blocked": False}
    if action in {"block", "confirm", "unblock"} and value in ADMIN_IDS:
        await callback.answer("Adminni bloklab bo'lmaydi.", show_alert=True)
        return

    await state.clear()
    if action == "block":
        await callback.answer()
        await callback.message.edit_text(
            f"{user_details(user)}\n\n🚫 Bloklashni tasdiqlaysizmi?",
            reply_markup=keyboard(
                [button("✅ Ha, bloklash", f"au:confirm:{value}")],
                [button("🔙 Orqaga", f"au:user:{value}")],
            ),
        )
        return
    if action in {"confirm", "unblock"}:
        set_user_blocked(value, action == "confirm")
        user["is_blocked"] = action == "confirm"
    await callback.answer()
    await callback.message.edit_text(user_details(user), reply_markup=user_keyboard(user))


@router.message(AdminUserStates.search, F.text)
async def search_users(message: Message, state: FSMContext):
    if not message.from_user or message.from_user.id not in ADMIN_IDS or message.chat.type != "private":
        await state.clear()
        return
    query = message.text.strip().lstrip("@")
    if not query or len(query) > 64 or (query.isdigit() and int(query) > 2**63 - 1):
        await message.answer("ID yoki @username'ni to'g'ri kiriting.")
        return
    user = find_managed_user(query)
    if not user and query.isdigit() and int(query) > 0:
        user = {"telegram_id": int(query), "username": None, "first_name": None, "is_blocked": False}
    if not user:
        await message.answer("Foydalanuvchi bazadan topilmadi. Telegram ID orqali ham qidirishingiz mumkin.")
        return
    await state.clear()
    await message.answer(user_details(user), reply_markup=user_keyboard(user))
