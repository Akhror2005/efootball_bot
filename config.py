import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

REQUIRED_CHANNELS = [
    "@Akhrorboi_eFootball",
    "@RazzokeShop",
    "@Razzoke_eFootball"
]

# E'lonlar faqat shu kanallarga yuboriladi.
POST_CHANNELS = [
    "@AkhrorboiShopChannel",
    "@RazzokeShop",
]

# Ixtiyoriy: bir kanaldagi yangi postlarni ikkinchi kanalga nusxalash.
# Kanal username'i (@kanal) yoki chat ID (-100...) ishlatish mumkin.
FORWARD_SOURCE_CHANNEL = os.getenv("FORWARD_SOURCE_CHANNEL", "").strip()
FORWARD_TARGET_CHANNEL = os.getenv("FORWARD_TARGET_CHANNEL", "").strip()

CHANNEL_LINKS = {
    "@Akhrorboi_eFootball": "https://t.me/Akhrorboi_eFootball",
    "@RazzokeShop": "https://t.me/RazzokeShop",
    "@Razzoke_eFootball":"https://t.me/Razzoke_eFootball"
}

ADMIN_IDS = [
    1157042774,
    7579990560,
]

DATABASE_PATH = "database/efootball.db"
