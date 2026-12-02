from html import escape
from pathlib import Path

from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InputMediaPhoto

BUY_POST_IMAGE = Path(__file__).resolve().parent / "olish.jpg"


def channel_post_text(data: dict) -> str:
    comment = escape((data.get("comment") or "").strip())
    note = comment or "Ko'rsatilmagan"
    username = data.get("username")
    if username:
        contact = f"@{escape(username)}"
    else:
        contact = (
            f'<a href="tg://user?id={int(data["submitter_id"])}">'
            "Telegram profili</a>"
        )

    if data.get("listing_type") == "buy" or ("budget" in data and "price" not in data):
        return (
            "⚽️━ <b>#OLINADI #FAQAT_TOZA</b> ━⚽️\n\n"
            f"💰 <b>BUDJET:</b> {data['budget']:,} so'm\n"
            f"📝 <b>Ma'lumot:</b> {note}\n\n"
            f"📞 <b>Murojaat:</b> {contact}\n\n"
            "<blockquote>👨‍💻 <b>OLDI SOTDI GARANT ADMINLAR:</b>\n"
            '<a href="https://t.me/Razzoke_garant">@Razzoke_garant</a>\n\n'
            "<b>GARANT TARTIBI:</b>\n"
            '<a href="https://t.me/razzoke_info">@razzoke_info</a>\n\n'
            "<b>ARZON DONAT XIZMATI:</b>\n"
            '<a href="https://t.me/RazzokeCoins">@RazzokeCoins</a>\n\n'
            "<b>ELON BERISH UCHUN:</b>\n"
            '<a href="https://t.me/RazzokeShop_bot">@RazzokeShop_bot</a></blockquote>'
        )

    sale_type = data.get("sale_type", "sale")
    sold = data.get("sold", False)
    if sold:
        note = f"<s>{note}</s>"
    if sale_type == "sale_exchange":
        heading = "<b>#SOTILDI #OBMEN</b>" if sold else "<b>#SOTILADI #OBMEN</b>"
        exchange_text = data.get("exchange_wanted") or "Kelishiladi"
    elif sale_type == "exchange":
        heading = "<b>#SOTILDI #OBMEN</b>" if sold else "<b>#OBMEN</b>"
        exchange_text = data.get("exchange_wanted") or "Kelishiladi"
    else:
        heading = "<b>#SOTILDI</b>" if sold else "<b>#SOTILADI</b>"
        exchange_text = "Yo'q"

    if sale_type == "exchange":
        price_text = "Kelishilgan (Obmen)"
    else:
        price_history = data.get("price_changes", [])
        price_parts = [
            f"<s>{change['old']:,} so'm</s>"
            for change in price_history
        ]
        price_parts.append(f"<b>{data['price']:,} so'm</b>" if price_history else f"{data['price']:,} so'm")
        price_text = " ➡️ ".join(price_parts)

    def sale_field(value: str) -> str:
        return f"<s>{value}</s>" if sold else value

    price_text = sale_field(price_text)
    exchange_text = sale_field(escape(exchange_text))
    accounts_text = sale_field(
        f"{escape(data.get('google', 'Noma’lum'))} &amp; "
        f"{escape(data.get('game_center', 'Noma’lum'))}"
    )
    contact_text = sale_field(contact)

    return (
        f"⚽️━ {heading} ━⚽️\n\n"
        f"💰 <b>Narx:</b> {price_text}\n"
        f"♻️ <b>Obmen ko'rish:</b> {exchange_text}\n"
        f"⚠️ <b>Google &amp; Game Center:</b> {accounts_text}\n"
        f"📞 <b>Murojaat:</b> {contact_text}\n\n"
        "<blockquote>📝 <b>Qo'shimcha ma'lumot:</b>\n"
        f"{note}\n\n"
        "♻️ <b>OLDI SOTDI GARANT ADMINLAR:</b>\n"
        '<a href="https://t.me/Razzoke_garant">@Razzoke_garant</a>\n\n'
        "<b>GARANT TARTIBI:</b>\n"
        '<a href="https://t.me/razzoke_info">@razzoke_info</a>\n\n'
        "<b>ARZON DONAT XIZMATI:</b>\n"
        '<a href="https://t.me/RazzokeCoins">@RazzokeCoins</a>\n\n'
        "<b>ELON BERISH UCHUN BOT:</b>\n"
        '<a href="https://t.me/RazzokeShop_bot">@RazzokeShop_bot</a></blockquote>'
    )


async def send_post(bot, chat_id: int | str, data: dict):
    """Send the same formatted post to a user preview or the channel."""
    text = channel_post_text(data)
    photos = data.get("photos", [])
    caption = text if len(text) <= 1000 else None

    if data.get("listing_type") == "buy" or ("budget" in data and "price" not in data):
        image = FSInputFile(BUY_POST_IMAGE)
        if caption:
            return await bot.send_photo(chat_id, image, caption=caption)
        text_message = await bot.send_message(chat_id, text)
        await bot.send_photo(chat_id, image)
        return text_message

    if not photos:
        return await bot.send_message(chat_id, text)

    if len(photos) == 1:
        if caption:
            return await bot.send_photo(chat_id, photos[0], caption=caption)
        text_message = await bot.send_message(chat_id, text)
        await bot.send_photo(chat_id, photos[0])
        return text_message

    media = [
        InputMediaPhoto(
            media=file_id,
            caption=caption if index == 0 else None,
            parse_mode=ParseMode.HTML if index == 0 and caption else None
        )
        for index, file_id in enumerate(photos[:10])
    ]
    text_message = None
    if not caption:
        text_message = await bot.send_message(chat_id, text)
    sent = await bot.send_media_group(chat_id, media)
    for start in range(10, len(photos), 10):
        batch = photos[start:start + 10]
        if len(batch) == 1:
            sent.append(await bot.send_photo(chat_id, batch[0]))
        else:
            sent.extend(await bot.send_media_group(
                chat_id,
                [InputMediaPhoto(media=file_id) for file_id in batch]
            ))
    return text_message or sent[0]
