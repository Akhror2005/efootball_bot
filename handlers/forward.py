import re
from html import escape

from aiogram import Router
from aiogram import Bot
from aiogram.types import Message
from aiogram.utils.formatting import html_decoration

from config import FORWARD_SOURCE_CHANNEL, FORWARD_TARGET_CHANNEL

router = Router()

TEXT_REPLACEMENTS = (
    ("@Razzoke_garant", "@akhrorboi"),
    ("https://t.me/Razzoke_garant", "https://t.me/akhrorboi"),
    ("Razzoke_eFootball", "Akhrorboi_eFootball"),
    ("https://t.me/RazzokeShop", "https://t.me/AkhrorboiShopChannel"),
    ("https://t.me/Razzokecoins", "https://t.me/Akhrorboicoins"),
)


def _rewritten_html(text: str, entities) -> tuple[str, bool]:
    """Convert Telegram formatting to HTML and replace configured mentions/links."""
    if entities:
        html_text = html_decoration.unparse(text, entities)
    else:
        html_text = escape(text)

    # Telegram username mentions can be wrapped in a user-ID link. Point that link
    # to the replacement username as well as changing its visible text.
    html_text = re.sub(
        r'(<a\s+href=["\'])tg://user\?id=\d+(["\'][^>]*>)@Razzoke_garant(</a>)',
        r"\1https://t.me/akhrorboi\2@akhrorboi\3",
        html_text,
        flags=re.IGNORECASE,
    )

    original = html_text
    for old, new in TEXT_REPLACEMENTS:
        html_text = re.sub(re.escape(old), new, html_text, flags=re.IGNORECASE)
    return html_text, html_text != original


def _matches_channel(configured: str, message: Message) -> bool:
    value = configured.strip()
    if not value:
        return False
    try:
        return message.chat.id == int(value)
    except ValueError:
        pass
    return (message.chat.username or "").lower() == value.lstrip("@").lower()


@router.channel_post()
async def forward_channel_post(message: Message, bot: Bot):
    """Copy posts from the configured source channel to the target channel."""
    if not FORWARD_SOURCE_CHANNEL or not FORWARD_TARGET_CHANNEL:
        return
    if not _matches_channel(FORWARD_SOURCE_CHANNEL, message):
        return

    text = message.text
    entities = message.entities
    is_caption = False
    if text is None and message.caption is not None:
        text = message.caption
        entities = message.caption_entities
        is_caption = True

    if text is not None:
        rewritten, changed = _rewritten_html(text, entities)
        if changed and not is_caption:
            await bot.send_message(
                chat_id=FORWARD_TARGET_CHANNEL,
                text=rewritten,
                parse_mode="HTML",
                disable_web_page_preview=False,
            )
            return
        if changed and is_caption:
            await bot.copy_message(
                chat_id=FORWARD_TARGET_CHANNEL,
                from_chat_id=message.chat.id,
                message_id=message.message_id,
                caption=rewritten,
                parse_mode="HTML",
            )
            return

    await bot.copy_message(
        chat_id=FORWARD_TARGET_CHANNEL,
        from_chat_id=message.chat.id,
        message_id=message.message_id,
    )
