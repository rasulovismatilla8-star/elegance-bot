from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from catalog import CATEGORIES, PRODUCTS, format_price, products_in_category

BTN_CATALOG = "🛍 Каталог и цены"
BTN_CART = "🛒 Корзина"
BTN_PRICE = "💰 Узнать цену"
BTN_CONTACTS = "📞 Контакты"


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_CATALOG)],
            [KeyboardButton(text=BTN_CART), KeyboardButton(text=BTN_PRICE)],
            [KeyboardButton(text=BTN_CONTACTS)],
        ],
        resize_keyboard=True,
    )


def categories_kb() -> InlineKeyboardMarkup:
    rows, row = [], []
    for key, title in CATEGORIES.items():
        row.append(InlineKeyboardButton(text=title, callback_data=f"cat:{key}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def products_kb(category: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{p['name']} — {format_price(p['price'])}",
                callback_data=f"prod:{pid}:1",
            )
        ]
        for pid, p in products_in_category(category).items()
    ]
    rows.append([InlineKeyboardButton(text="⬅️ К категориям", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_kb(pid: str, qty: int) -> InlineKeyboardMarkup:
    category = PRODUCTS[pid]["category"]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➖", callback_data=f"prod:{pid}:{max(1, qty - 1)}"),
                InlineKeyboardButton(text=f"{qty} шт.", callback_data="noop"),
                InlineKeyboardButton(text="➕", callback_data=f"prod:{pid}:{min(99, qty + 1)}"),
            ],
            [InlineKeyboardButton(text="✅ В корзину", callback_data=f"add:{pid}:{qty}")],
            [
                InlineKeyboardButton(text="⬅️ Назад", callback_data=f"cat:{category}"),
                InlineKeyboardButton(text="🛒 Корзина", callback_data="cart"),
            ],
        ]
    )


def search_results_kb(results: dict) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{p['name']} — {format_price(p['price'])}",
                callback_data=f"prod:{pid}:1",
            )
        ]
        for pid, p in results.items()
    ]
    rows.append([InlineKeyboardButton(text="🛍 Весь каталог", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_kb(cart: dict) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"❌ {PRODUCTS[pid]['name']}", callback_data=f"del:{pid}"
            )
        ]
        for pid in cart
    ]
    if cart:
        rows.append([InlineKeyboardButton(text="📝 Оформить заказ", callback_data="checkout")])
        rows.append([InlineKeyboardButton(text="🗑 Очистить корзину", callback_data="clear")])
    rows.append([InlineKeyboardButton(text="🛍 Продолжить покупки", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def after_add_kb(category: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛒 Перейти в корзину", callback_data="cart")],
            [InlineKeyboardButton(text="⬅️ Ещё из этой категории", callback_data=f"cat:{category}")],
            [InlineKeyboardButton(text="🛍 Все категории", callback_data="catalog")],
        ]
    )


def phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить номер", request_contact=True)],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True,
    )


def confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить заказ", callback_data="confirm")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_order")],
        ]
    )
