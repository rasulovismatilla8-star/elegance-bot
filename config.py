import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv, set_key

# Консоль Windows по умолчанию не умеет печатать эмодзи и стрелки — переключаем на UTF-8
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ENV_PATH = Path(__file__).with_name(".env")
EXAMPLE_PATH = Path(__file__).with_name(".env.example")

# Если .env нет — создаём его из шаблона
if not ENV_PATH.exists() and EXAMPLE_PATH.exists():
    ENV_PATH.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")

load_dotenv(ENV_PATH)

TOKEN_RE = re.compile(r"^\d{5,}:[\w-]{30,}$")


def _ask_token() -> str:
    """Спрашивает токен в консоли и сохраняет его в .env."""
    print(
        "\n=== Токен бота не найден ===\n"
        "1. Откройте в Telegram @BotFather\n"
        "2. Отправьте /newbot (или /mybots → ваш бот → API Token)\n"
        "3. Скопируйте токен вида 1234567890:AAH...\n"
    )
    while True:
        try:
            token = input("Вставьте токен и нажмите Enter: ")
        except (EOFError, KeyboardInterrupt):
            raise SystemExit("\nBOT_TOKEN не задан. Укажите токен от @BotFather в файле .env")
        token = token.strip().strip('"').strip("'")
        if TOKEN_RE.match(token):
            set_key(str(ENV_PATH), "BOT_TOKEN", token, quote_mode="never")
            print("Токен сохранён в .env ✅\n")
            return token
        print("Это не похоже на токен. Пример: 1234567890:AAHfiqksKZ8WmR2zSjiQ7_v4TMAKdiHm9T0")


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not TOKEN_RE.match(BOT_TOKEN):
    if sys.stdin and sys.stdin.isatty():
        BOT_TOKEN = _ask_token()
    else:
        raise SystemExit("BOT_TOKEN не задан. Укажите токен от @BotFather в файле .env")

# ID администратора (или группы), куда приходят заказы. Можно оставить пустым.
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

SHOP_NAME = os.getenv("SHOP_NAME", "Elegance")
SHOP_PHONE = os.getenv("SHOP_PHONE", "+996 000 000 000")
SHOP_ADDRESS = os.getenv("SHOP_ADDRESS", "г. Бишкек, ул. Примерная, 1")
SHOP_SITE = os.getenv("SHOP_SITE", "https://elegance.example")
SHOP_HOURS = os.getenv("SHOP_HOURS", "Ежедневно 9:00–20:00")
