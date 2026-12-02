import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = 8693901649

if not BOT_TOKEN:
    raise ValueError("Не указан BOT_TOKEN в переменных окружения")
