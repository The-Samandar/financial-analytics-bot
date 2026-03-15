"""
Конфигурация бота.
Все параметры берутся из переменных окружения (.env файл).
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
BOT_TOKEN: str = os.environ["BOT_TOKEN"]

# Google Sheets
GOOGLE_CREDENTIALS_FILE: str = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_ID: str = os.environ["SPREADSHEET_ID"]
WORKSHEET_NAME: str = os.getenv("WORKSHEET_NAME", "Операции")

# Удаление сообщений об успехе через 15 минут
DELETE_AFTER_SECONDS: int = int(os.getenv("DELETE_AFTER_SECONDS", "900"))
