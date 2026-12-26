import logging
import re

from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from keyboards.main import main_menu
from keyboards.posts import post_menu
from config import ADMIN_IDS
from database import list_user_posts, get_user_post, update_pending_post_payload
from post_format import channel_post_text, send_post

router = Router()


class MyPostStates(StatesGroup):
    waiting_new_price = State()


@router.message(F.text == "📢 E'lon joylash")
async def post_menu_handler(message: Message):
    await message.answer(
        "Qaysi turdagi e'lon joylamoqchisiz?",
        reply_markup=post_menu()
    )


@router.message(F.text == "📂 E'lonlarim")
async def my_posts_handler(message: Message):
    await show_my_posts(message, message.from_user.id)


def my_posts_keyboard(posts: list[dict]) -> InlineKeyboardMarkup:
    status_icons = {
        "pending": "⏳",
        "publishing": "📤",
        "published": "✅",
        "cancelled": "❌",
        "failed": "⚠️",
    }
    buttons = [
        [InlineKeyboardButton(
            text=f"{status_icons.get(post['status'], '📄')} E'lon #{post['id']}",
            callback_data=f"myads:open:{post['id']}"
        )]
        for post in posts
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def show_my_posts(message: Message, user_id: int):
    posts = list_user_posts(user_id)
    if not posts:
        await message.answer("📭 Siz hali e'lon yubormagansiz.")
        return

    await message.answer(
        f"📂 <b>E'lonlaringiz</b> · {len(posts)} ta\nKo'rish uchun e'lonni tanlang:",
        reply_markup=my_posts_keyboard(posts)
    )


def post_actions_keyboard(post: dict) -> InlineKeyboardMarkup:
    post_id = post["id"]
    payload = post["payload"]
    rows = []
    if post["status"] == "published":
        rows.append([InlineKeyboardButton(
            text="🔎 Postni ko'rish", callback_data=f"myads:view:{post_id}"
        )])
        if payload.get("published_messages") and payload.get("listing_type") != "buy":
            if not payload.get("sold"):
                rows.append([InlineKeyboardButton(
                    text="✅ Sotildi deb belgilash", callback_data=f"myads:sold:{post_id}"
                )])
            if payload.get("price") is not None and not payload.get("sold"):
                changes = payload.get("price_changes", [])
                if len(changes) < 2:
                    rows.append([InlineKeyboardButton(
                        text=f"💰 Narxni o'zgartirish ({len(changes)}/2)",
                        callback_data=f"myads:price:{post_id}"
                    )])
    rows.append([InlineKeyboardButton(text="↩️ Orqaga", callback_data="myads:list")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def edit_published_post(bot, post: dict) -> list[str]:
    payload = post["payload"]
    text = channel_post_text(payload)
    failed = []
    for channel, location in payload.get("published_messages", {}).items():
        try:
            if location.get("field") == "caption":
                await bot.edit_message_caption(
                    chat_id=channel,
                    message_id=location["message_id"],
                    caption=text,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await bot.edit_message_text(
                    chat_id=channel,
                    message_id=location["message_id"],
                    text=text,
                    parse_mode=ParseMode.HTML,
                )
        except Exception:
            logging.exception("E'lon postini %s kanalida tahrirlab bo'lmadi", channel)
            failed.append(channel)
    return failed


def get_owned_post(user_id: int, callback_data: str):
    try:
        post_id = int(callback_data.rsplit(":", 1)[1])
    except (ValueError, AttributeError):
        return None
    return get_user_post(user_id, post_id)


@router.callback_query(F.data == "myads:list")
async def my_posts_back(callback: CallbackQuery):
    await callback.answer()
    await show_my_posts(callback.message, callback.from_user.id)


@router.callback_query(F.data.startswith("myads:open:"))
async def my_post_open(callback: CallbackQuery):
    post = get_owned_post(callback.from_user.id, callback.data)
    if not post:
        await callback.answer("E'lon topilmadi.", show_alert=True)
        return
    await callback.answer()
    await send_post(callback.bot, callback.from_user.id, post["payload"])
    labels = {
        "pending": "⏳ Admin ko'rib chiqyapti",
        "publishing": "📤 Kanalga joylanmoqda",
        "published": "✅ Kanalga joylangan",
        "cancelled": "❌ Bekor qilingan",
        "failed": "⚠️ Adminga yuborilmagan",
    }
    await callback.message.answer(
        f"<b>#{post['id']} · {labels.get(post['status'], post['status'])}</b>"
        + (
            "\n⚠️ Bu e'lon eski versiyada joylangan; kanal postini boshqarish amallari mavjud emas."
            if post["status"] == "published" and not post["payload"].get("published_messages")
            else ""
        ),
        reply_markup=post_actions_keyboard(post)
    )


@router.callback_query(F.data.startswith("myads:view:"))
async def my_post_view(callback: CallbackQuery):
    post = get_owned_post(callback.from_user.id, callback.data)
    if not post:
        await callback.answer("E'lon topilmadi.", show_alert=True)
        return
    await callback.answer("Post ko'rsatildi.")
    await send_post(callback.bot, callback.from_user.id, post["payload"])


@router.callback_query(F.data.startswith("myads:sold:"))
async def my_post_mark_sold(callback: CallbackQuery):
    post = get_owned_post(callback.from_user.id, callback.data)
    if not post or post["status"] != "published":
        await callback.answer("Joylangan e'lon topilmadi.", show_alert=True)
        return
    if not post["payload"].get("published_messages"):
        await callback.answer("Bu eski e'lon, kanal postini tahrirlash ma'lumoti yo'q.", show_alert=True)
        return
    if post["payload"].get("sold"):
        await callback.answer("Bu e'lon allaqachon sotilgan deb belgilangan.", show_alert=True)
        return

    post["payload"]["sold"] = True
    update_pending_post_payload(post["id"], post["payload"])
    failed = await edit_published_post(callback.bot, post)
    await callback.answer("Sotildi deb belgilandi." if not failed else "Holat saqlandi, ayrim kanalda post yangilanmadi.", show_alert=bool(failed))
    await callback.message.edit_reply_markup(reply_markup=post_actions_keyboard(post))


@router.callback_query(F.data.startswith("myads:price:"))
async def my_post_change_price(callback: CallbackQuery, state: FSMContext):
    post = get_owned_post(callback.from_user.id, callback.data)
    if not post or post["status"] != "published" or post["payload"].get("price") is None:
        await callback.answer("Narxini o'zgartirish mumkin bo'lgan e'lon topilmadi.", show_alert=True)
        return
    if not post["payload"].get("published_messages"):
        await callback.answer("Bu eski e'lon, kanal postini tahrirlash ma'lumoti yo'q.", show_alert=True)
        return
    changes = post["payload"].get("price_changes", [])
    if post["payload"].get("sold") or len(changes) >= 2:
        await callback.answer("Narxni o'zgartirish limiti tugagan.", show_alert=True)
        return
    await callback.answer()
    await state.set_state(MyPostStates.waiting_new_price)
    await state.update_data(post_id=post["id"])
    await callback.message.answer(
        f"Hozirgi narx: <b>{post['payload']['price']:,} so'm</b>.\n"
        "Yangi narxni raqam bilan yuboring:"
    )


@router.message(MyPostStates.waiting_new_price, F.text)
async def my_post_new_price(message: Message, state: FSMContext):
    digits = re.sub(r"\D", "", message.text or "")
    if not digits or int(digits) <= 0:
        await message.answer("❌ Yangi narxni musbat raqam bilan kiriting.")
        return

    state_data = await state.get_data()
    post = get_user_post(message.from_user.id, int(state_data.get("post_id", 0)))
    if not post or post["status"] != "published":
        await state.clear()
        await message.answer("E'lon topilmadi yoki endi joylangan holatda emas.")
        return
    payload = post["payload"]
    changes = payload.get("price_changes", [])
    if payload.get("sold") or len(changes) >= 2:
        await state.clear()
        await message.answer("Narxni o'zgartirish limiti tugagan yoki e'lon sotilgan.")
        return

    new_price = int(digits)
    old_price = int(payload["price"])
    if new_price == old_price:
        await message.answer("Yangi narx hozirgi narx bilan bir xil. Boshqa narx kiriting:")
        return
    payload.setdefault("price_changes", []).append({"old": old_price, "new": new_price})
    payload["price"] = new_price
    update_pending_post_payload(post["id"], payload)
    post["payload"] = payload

    failed = await edit_published_post(message.bot, post)
    reply_failures = []
    for channel, location in payload.get("published_messages", {}).items():
        try:
            await message.bot.send_message(
                chat_id=channel,
                text=f"⚡️ <b>#FAST</b>\n💰 Yangi narx: <b>{new_price:,} so'm</b>",
                parse_mode=ParseMode.HTML,
                reply_to_message_id=location["message_id"],
            )
        except Exception:
            logging.exception("#FAST xabari %s kanalida yuborilmadi", channel)
            reply_failures.append(channel)

    await state.clear()
    if failed or reply_failures:
        await message.answer(
            f"Narx {new_price:,} so'mga o'zgartirildi, ammo ayrim kanalda yangilash yoki #FAST javobi bajarilmadi."
        )
    else:
        await message.answer(
            f"✅ Narx o'zgartirildi: <s>{old_price:,} so'm</s> ➡️ <b>{new_price:,} so'm</b>.\n"
            f"#FAST xabari eski postga javob qilib yuborildi. Qolgan o'zgartirish: {1 - len(changes)} ta."
        )


@router.callback_query(F.data == "listing:back")
async def back_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "Asosiy menyu:",
        reply_markup=main_menu(callback.from_user.id)
    )


@router.message(F.text == "👨‍💼 Admin")
async def admin_handler(message: Message):
    if not ADMIN_IDS:
        await message.answer("Admin aloqa ma'lumotlari sozlanmagan.")
        return

    admin_buttons = [
        [InlineKeyboardButton(
            text=f"✉️ Admin {index} bilan bog'lanish",
            url=f"tg://user?id={admin_id}"
        )]
        for index, admin_id in enumerate(ADMIN_IDS, start=1)
    ]
    await message.answer(
        "<b>🛍 ADMIN GARANT NARXLARI</b>\n\n"

        "<blockquote>🔴 <b>Agar xaridor Gmail parolini o'zi o'zgartirsa:</b>\n\n"
        "▪️ 1 000 – 99 000 so'm: <b>5 000 so'm</b> ⚡️\n"
        "▪️ 100 000 – 400 000 so'm: <b>10 000 so'm</b> ⚡️\n"
        "▪️ 401 000 – 999 000 so'm: <b>15 000 so'm</b> ⚡️\n"
        "▪️ 1 000 000 so'm +: <b>20 000 so'm</b> ⚡️\n\n"

        "🔴 <b>Agar garant admin Gmail parolini o'zgartirsa:</b>\n\n"
        "▪️ 1 000 – 99 000 so'm: <b>10 000 so'm</b> ⚡️\n"
        "▪️ 100 000 – 400 000 so'm: <b>15 000 so'm</b> ⚡️\n"
        "▪️ 401 000 – 999 000 so'm: <b>20 000 so'm</b> ⚡️\n"
        "▪️ 1 000 000 so'm +: <b>25 000 so'm</b> ⚡️\n\n"

        "🔄 <b>Obmen uchun:</b>\n\n"
        "▪️ 1 000 – 199 000 so'm: <b>15 000 so'm</b> ⚡️\n"
        "▪️ 200 000 – 999 000 so'm: <b>20 000 so'm</b> ⚡️\n"
        "▪️ 1 000 000 so'm +: <b>25 000 so'm</b> ⚡️\n\n"

        "⚠️ <b>Doplata bo'lsa, narxi oshadi!</b>\n\n"

        "👍 Game Center ko'rib berish: <b>5 000 so'm</b>\n"
        "👍 Google Play ko'rib berish: <b>5 000 so'm</b>\n"
        "🔵 Email almashtirish: <b>5 000 so'm</b>\n\n"

        "🟥 <b>Savdo bekor qilinsa, admin puli qaytarilmaydi.</b></blockquote>\n\n"

        "📩 <b>Garant xizmatidan foydalanish uchun adminlardan birini tanlang:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=admin_buttons)
    )
