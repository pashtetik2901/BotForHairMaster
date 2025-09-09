import os
import json
from dotenv import load_dotenv
from pathlib import Path
from typing import List


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


if os.path.exists(os.path.join(BASE_DIR, '.env.local')):
    load_dotenv(os.path.join(BASE_DIR, '.env.local'))
else:
    load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    LOG_ROTATE_DAYS = int(os.getenv('LOG_ROTATE_DAYS', 1))
    BASE_DIR = Path(__file__).parent.parent
    SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
    GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_PATH')
    ADMIN_IDS = json.loads(os.getenv("ADMIN_IDS", "[]"))