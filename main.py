import asyncio
import logging
from html import escape

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.types import BotCommand, CallbackQuery, Message

import keyboards as kb
from catalog import CATEGORIES, PRODUCTS, format_price, search_products
from dotenv import set_key

from config import (
    ADMIN_ID,
    ENV_PATH,
    BOT_TOKEN,
    SHOP_ADDRESS,
    SHOP_HOURS,
    SHOP_NAME,
    SHOP_PHONE,
    SHOP_SITE,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

dp = Dispatcher()

# Корзины пользователей: {user_id: {product_id: qty}}. Хранятся в памяти.
carts: dict[int, dict[str, int]] = {}

# Куда отправлять заказы. В .env можно указать числовой ID или @username.
# Если указан @username, бот узнает числовой ID, когда этот человек напишет боту,
# и сам сохранит его в .env.
ADMIN_USERNAME = ADMIN_ID[1:].lower() if ADMIN_ID.startswith("@") else ""
admin_chat_id: str = "" if ADMIN_USERNAME else ADMIN_ID


@dp.message.outer_middleware()
async def remember_admin(handler, event: Message, data):
    global admin_chat_id
    user = event.from_user
    if ADMIN_USERNAME and not admin_chat_id and user and (user.username or "").lower() == ADMIN_USERNAME:
        admin_chat_id = str(user.id)
        set_key(str(ENV_PATH), "ADMIN_ID", admin_chat_id, quote_mode="never")
        logging.info("Администратор @%s найден, ID %s сохранён в .env", user.username, admin_chat_id)
        await event.answer("✅ Вы назначены администратором. Сюда будут приходить заказы.")
    return await handler(event, data)


class Order(StatesGroup):
    name = State()
    phone = State()
    address = State()
    confirm = State()


class PriceSearch(StatesGroup):
    query = State()


# ---------- Вспомогательное ----------

def get_cart(user_id: int) -> dict[str, int]:
    return carts.setdefault(user_id, {})


def cart_text(cart: dict[str, int]) -> str:
    if not cart:
        return "🛒 Ваша корзина пуста."
    lines = ["🛒 <b>Ваша корзина:</b>\n"]
    total = 0
    for pid, qty in cart.items():
        p = PRODUCTS[pid]
        subtotal = p["price"] * qty
        total += subtotal
        lines.append(f"• {p['name']}\n   {qty} × {format_price(p['price'])} = {format_price(subtotal)}")
    lines.append(f"\n<b>Итого: {format_price(total)}</b>")
    return "\n".join(lines)


def product_text(pid: str) -> str:
    p = PRODUCTS[pid]
    return (
        f"<b>{p['name']}</b>\n\n"
        f"{p['description']}\n\n"
        f"💰 Цена: <b>{format_price(p['price'])}</b>"
    )


async def show_catalog(message: Message, edit: bool = False) -> None:
    text = f"🛍 <b>Каталог {SHOP_NAME}</b>\n\nВыберите категорию:"
    if edit:
        try:
            await message.edit_text(text, reply_markup=kb.categories_kb())
            return
        except Exception:
            # сообщение с фото нельзя превратить в текст — отправим новое
            pass
    await message.answer(text, reply_markup=kb.categories_kb())


async def edit_or_send(call: CallbackQuery, text: str, markup) -> None:
    try:
        await call.message.edit_text(text, reply_markup=markup)
    except Exception:
        await call.message.answer(text, reply_markup=markup)


# ---------- Старт и меню ----------

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    name = escape(message.from_user.first_name or "")
    await message.answer(
        f"Здравствуйте, {name}! 👋\n"
        f"Добро пожаловать в мебельный салон <b>{SHOP_NAME}</b>.\n\n"
        "Здесь вы можете посмотреть товары и цены, выбрать мебель и оформить заказ.",
        reply_markup=kb.main_menu(),
    )
    # Сразу показываем каталог с выбором товаров
    await show_catalog(message)


@dp.message(Command("id"))
async def cmd_id(message: Message) -> None:
    await message.answer(
        f"Ваш Telegram ID: <code>{message.from_user.id}</code>\n"
        "Впишите его в .env в строку ADMIN_ID=, чтобы получать заказы."
    )


@dp.message(Command("catalog"))
@dp.message(F.text == kb.BTN_CATALOG)
async def menu_catalog(message: Message, state: FSMContext) -> None:
    await state.clear()
    await show_catalog(message)


@dp.message(Command("cart"))
@dp.message(F.text == kb.BTN_CART)
async def menu_cart(message: Message, state: FSMContext) -> None:
    await state.clear()
    cart = get_cart(message.from_user.id)
    await message.answer(cart_text(cart), reply_markup=kb.cart_kb(cart))


@dp.message(F.text == kb.BTN_CONTACTS)
async def menu_contacts(message: Message) -> None:
    await message.answer(
        f"📍 <b>{SHOP_NAME}</b>\n\n"
        f"Адрес: {SHOP_ADDRESS}\n"
        f"Телефон: {SHOP_PHONE}\n"
        f"Режим работы: {SHOP_HOURS}\n"
        f"Сайт: {SHOP_SITE}"
    )


@dp.message(F.text == kb.BTN_PRICE)
async def menu_price(message: Message, state: FSMContext) -> None:
    await state.set_state(PriceSearch.query)
    await message.answer(
        "Напишите название товара, например: <i>диван</i>, <i>Milano</i>, <i>шкаф</i>.\n"
        "Я пришлю цену.",
        reply_markup=kb.cancel_kb(),
    )


# ---------- Отмена ----------

@dp.message(F.text == "❌ Отмена")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Отменено.", reply_markup=kb.main_menu())


# ---------- Каталог (inline) ----------

@dp.callback_query(F.data == "catalog")
async def cb_catalog(call: CallbackQuery) -> None:
    await show_catalog(call.message, edit=True)
    await call.answer()


@dp.callback_query(F.data.startswith("cat:"))
async def cb_category(call: CallbackQuery) -> None:
    category = call.data.split(":", 1)[1]
    if category not in CATEGORIES:
        await call.answer("Категория не найдена", show_alert=True)
        return
    text = f"<b>{CATEGORIES[category]}</b>\n\nВыберите товар:"
    if call.message.photo:
        await call.message.delete()
        await call.message.answer(text, reply_markup=kb.products_kb(category))
    else:
        await edit_or_send(call, text, kb.products_kb(category))
    await call.answer()


@dp.callback_query(F.data.startswith("prod:"))
async def cb_product(call: CallbackQuery) -> None:
    _, pid, qty = call.data.split(":")
    if pid not in PRODUCTS:
        await call.answer("Товар не найден", show_alert=True)
        return
    qty = int(qty)
    text = product_text(pid)
    markup = kb.product_kb(pid, qty)
    photo = PRODUCTS[pid].get("photo")

    try:
        if photo and not call.message.photo:
            await call.message.delete()
            await call.message.answer_photo(photo, caption=text, reply_markup=markup)
        elif photo:
            await call.message.edit_caption(caption=text, reply_markup=markup)
        elif call.message.photo:
            await call.message.delete()
            await call.message.answer(text, reply_markup=markup)
        else:
            await call.message.edit_text(text, reply_markup=markup)
    except Exception:
        # Например, количество не изменилось (нажали ➖ при 1 шт.)
        pass
    await call.answer()


@dp.callback_query(F.data == "noop")
async def cb_noop(call: CallbackQuery) -> None:
    await call.answer()


@dp.callback_query(F.data.startswith("add:"))
async def cb_add(call: CallbackQuery) -> None:
    _, pid, qty = call.data.split(":")
    if pid not in PRODUCTS:
        await call.answer("Товар не найден", show_alert=True)
        return
    cart = get_cart(call.from_user.id)
    cart[pid] = min(99, cart.get(pid, 0) + int(qty))
    p = PRODUCTS[pid]
    await call.answer(f"Добавлено: {p['name']} × {qty}")
    text = f"✅ <b>{p['name']}</b> × {qty} добавлен в корзину.\n\n{cart_text(cart)}"
    if call.message.photo:
        await call.message.delete()
        await call.message.answer(text, reply_markup=kb.after_add_kb(p["category"]))
    else:
        await edit_or_send(call, text, kb.after_add_kb(p["category"]))


# ---------- Корзина ----------

@dp.callback_query(F.data == "cart")
async def cb_cart(call: CallbackQuery) -> None:
    cart = get_cart(call.from_user.id)
    if call.message.photo:
        await call.message.delete()
        await call.message.answer(cart_text(cart), reply_markup=kb.cart_kb(cart))
    else:
        await edit_or_send(call, cart_text(cart), kb.cart_kb(cart))
    await call.answer()


@dp.callback_query(F.data.startswith("del:"))
async def cb_delete(call: CallbackQuery) -> None:
    pid = call.data.split(":", 1)[1]
    cart = get_cart(call.from_user.id)
    cart.pop(pid, None)
    await edit_or_send(call, cart_text(cart), kb.cart_kb(cart))
    await call.answer("Удалено")


@dp.callback_query(F.data == "clear")
async def cb_clear(call: CallbackQuery) -> None:
    carts[call.from_user.id] = {}
    await edit_or_send(call, cart_text({}), kb.cart_kb({}))
    await call.answer("Корзина очищена")


# ---------- Оформление заказа ----------

@dp.callback_query(F.data == "checkout")
async def cb_checkout(call: CallbackQuery, state: FSMContext) -> None:
    if not get_cart(call.from_user.id):
        await call.answer("Корзина пуста", show_alert=True)
        return
    await state.set_state(Order.name)
    await call.message.answer("Как к вам обращаться? Введите ваше имя:", reply_markup=kb.cancel_kb())
    await call.answer()


@dp.message(Order.name, F.text)
async def order_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(Order.phone)
    await message.answer(
        "Отправьте номер телефона кнопкой ниже или введите вручную:",
        reply_markup=kb.phone_kb(),
    )


@dp.message(Order.phone, F.contact)
@dp.message(Order.phone, F.text)
async def order_phone(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number if message.contact else message.text.strip()
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 9:
        await message.answer("Похоже, номер введён неверно. Попробуйте ещё раз:")
        return
    await state.update_data(phone=phone)
    await state.set_state(Order.address)
    await message.answer(
        "Введите адрес доставки (или напишите «самовывоз»):",
        reply_markup=kb.cancel_kb(),
    )


@dp.message(Order.address, F.text)
async def order_address(message: Message, state: FSMContext) -> None:
    await state.update_data(address=message.text.strip())
    await state.set_state(Order.confirm)
    data = await state.get_data()
    cart = get_cart(message.from_user.id)
    await message.answer("Проверьте заказ:", reply_markup=kb.main_menu())
    await message.answer(
        f"{cart_text(cart)}\n\n"
        f"👤 Имя: {escape(data['name'])}\n"
        f"📱 Телефон: {escape(data['phone'])}\n"
        f"📍 Адрес: {escape(data['address'])}",
        reply_markup=kb.confirm_kb(),
    )


@dp.callback_query(Order.confirm, F.data == "confirm")
async def cb_confirm(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    cart = get_cart(call.from_user.id)
    if not cart:
        await call.answer("Корзина пуста", show_alert=True)
        await state.clear()
        return

    user = call.from_user
    username = f"@{user.username}" if user.username else "—"
    order_text = (
        f"🆕 <b>Новый заказ — {SHOP_NAME}</b>\n\n"
        f"{cart_text(cart)}\n\n"
        f"👤 Имя: {escape(data['name'])}\n"
        f"📱 Телефон: {escape(data['phone'])}\n"
        f"📍 Адрес: {escape(data['address'])}\n"
        f"Telegram: {escape(username)} (id {user.id})"
    )

    if admin_chat_id:
        try:
            await bot.send_message(admin_chat_id, order_text)
        except Exception as e:
            logging.error("Не удалось отправить заказ админу: %s", e)
    else:
        logging.info("Новый заказ (ADMIN_ID не задан):\n%s", order_text)

    carts[user.id] = {}
    await state.clear()
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(
        "✅ Спасибо! Заказ принят.\n"
        f"Менеджер {SHOP_NAME} свяжется с вами в ближайшее время для подтверждения.",
        reply_markup=kb.main_menu(),
    )
    await call.answer()


@dp.callback_query(F.data == "cancel_order")
async def cb_cancel_order(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer("Оформление отменено. Корзина сохранена.", reply_markup=kb.main_menu())
    await call.answer()


# ---------- Ответы на вопросы о цене ----------

PRICE_WORDS = ("цена", "цены", "стоит", "сколько", "прайс", "стоимость", "баа", "канча")


async def answer_price(message: Message, query: str) -> bool:
    results = search_products(query)
    if not results:
        return False
    if len(results) == 1:
        pid = next(iter(results))
        await message.answer(product_text(pid), reply_markup=kb.product_kb(pid, 1))
    else:
        lines = ["💰 <b>Нашёл товары:</b>\n"]
        lines += [f"• {p['name']} — <b>{format_price(p['price'])}</b>" for p in results.values()]
        await message.answer("\n".join(lines), reply_markup=kb.search_results_kb(results))
    return True


@dp.message(PriceSearch.query, F.text)
async def price_query(message: Message, state: FSMContext) -> None:
    if await answer_price(message, message.text):
        await state.clear()
        await message.answer("Можете выбрать товар выше 👆", reply_markup=kb.main_menu())
    else:
        await message.answer("Не нашёл такой товар. Попробуйте другое слово или откройте каталог.")


@dp.message(F.text)
async def free_text(message: Message) -> None:
    """Любой текст: пробуем найти товар и ответить ценой."""
    text = message.text.lower()
    # убираем слова-вопросы, ищем по оставшимся словам
    words = [w.strip("?!.,") for w in text.split()]
    words = [w for w in words if w and w not in PRICE_WORDS and len(w) > 2]

    for query in [" ".join(words)] + words:
        # отрезаем окончания: «диваны» → «диван», «кровать» → «кроват»
        for q in (query, query[:-1], query[:-2]):
            if len(q) >= 3 and await answer_price(message, q):
                return

    await message.answer(
        "Не совсем понял вопрос 🤔\n"
        "Откройте каталог, чтобы посмотреть товары и цены, или напишите название товара.",
        reply_markup=kb.categories_kb(),
    )


async def main() -> None:
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    try:
        me = await bot.get_me()
    except TelegramUnauthorizedError:
        await bot.session.close()
        raise SystemExit(
            "❌ Telegram отклонил токен. Проверьте BOT_TOKEN в файле .env "
            "(скопируйте его заново в @BotFather → /mybots → API Token)."
        )
    except TelegramNetworkError:
        await bot.session.close()
        raise SystemExit("❌ Нет связи с Telegram. Проверьте интернет (или VPN) и запустите снова.")

    await bot.set_my_commands([
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="catalog", description="Каталог и цены"),
        BotCommand(command="cart", description="Корзина"),
    ])
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот @%s (%s) запущен. Откройте https://t.me/%s", me.username, SHOP_NAME, me.username)
    if ADMIN_USERNAME and not admin_chat_id:
        logging.warning("Чтобы получать заказы, напишите боту /start с аккаунта @%s", ADMIN_USERNAME)
    elif not admin_chat_id:
        logging.warning("ADMIN_ID не задан — заказы будут только в консоли. Напишите боту /id, чтобы узнать свой ID.")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as e:
        if isinstance(e, SystemExit) and e.code not in (None, 0):
            raise
        logging.info("Бот остановлен")
