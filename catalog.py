"""Каталог мебельного салона Elegance.

Редактируйте товары и цены здесь. Цены — в сомах.
photo — ссылка на фото (URL) или file_id из Telegram; None — без фото.
"""

CURRENCY = "сом"

CATEGORIES = {
    "sofas": "🛋 Диваны",
    "beds": "🛏 Кровати",
    "wardrobes": "🚪 Шкафы",
    "tables": "🍽 Столы",
    "chairs": "🪑 Стулья",
    "armchairs": "💺 Кресла",
}

PRODUCTS = {
    # --- Диваны ---
    "sofa_milano": {
        "category": "sofas",
        "name": "Диван «Milano»",
        "price": 54900,
        "description": "Прямой трёхместный диван, велюр, механизм «еврокнижка». 230×95 см.",
        "photo": None,
    },
    "sofa_verona": {
        "category": "sofas",
        "name": "Угловой диван «Verona»",
        "price": 78500,
        "description": "Угловой диван с ящиком для белья, рогожка. 280×170 см.",
        "photo": None,
    },
    "sofa_lounge": {
        "category": "sofas",
        "name": "Диван «Lounge»",
        "price": 42000,
        "description": "Компактный двухместный диван для гостиной или офиса. 160×85 см.",
        "photo": None,
    },
    # --- Кровати ---
    "bed_royal": {
        "category": "beds",
        "name": "Кровать «Royal» 180×200",
        "price": 61500,
        "description": "Двуспальная кровать с мягким изголовьем и подъёмным механизмом.",
        "photo": None,
    },
    "bed_nordic": {
        "category": "beds",
        "name": "Кровать «Nordic» 160×200",
        "price": 38900,
        "description": "Массив сосны, скандинавский стиль, ортопедическое основание.",
        "photo": None,
    },
    "bed_kids": {
        "category": "beds",
        "name": "Детская кровать «Sonya» 90×190",
        "price": 21500,
        "description": "Кровать с бортиками и двумя выдвижными ящиками.",
        "photo": None,
    },
    # --- Шкафы ---
    "wardrobe_slide": {
        "category": "wardrobes",
        "name": "Шкаф-купе «Slide» 3 двери",
        "price": 67000,
        "description": "Шкаф-купе с зеркалом, 240×60×220 см.",
        "photo": None,
    },
    "wardrobe_classic": {
        "category": "wardrobes",
        "name": "Шкаф «Classic» 2 двери",
        "price": 33400,
        "description": "Распашной шкаф с полками и штангой, 100×55×200 см.",
        "photo": None,
    },
    # --- Столы ---
    "table_oak": {
        "category": "tables",
        "name": "Обеденный стол «Oak»",
        "price": 29900,
        "description": "Раскладной стол из дуба, 140(180)×80 см, на 6–8 персон.",
        "photo": None,
    },
    "table_glass": {
        "category": "tables",
        "name": "Журнальный стол «Glass»",
        "price": 12800,
        "description": "Закалённое стекло и металлический каркас, 100×55 см.",
        "photo": None,
    },
    "table_desk": {
        "category": "tables",
        "name": "Письменный стол «Study»",
        "price": 17500,
        "description": "Стол с тумбой на 3 ящика, 120×60 см.",
        "photo": None,
    },
    # --- Стулья ---
    "chair_velvet": {
        "category": "chairs",
        "name": "Стул «Velvet»",
        "price": 6900,
        "description": "Мягкий стул, велюр, ножки из металла под золото.",
        "photo": None,
    },
    "chair_wood": {
        "category": "chairs",
        "name": "Стул «Wood»",
        "price": 4500,
        "description": "Классический деревянный стул из бука.",
        "photo": None,
    },
    # --- Кресла ---
    "armchair_relax": {
        "category": "armchairs",
        "name": "Кресло «Relax»",
        "price": 24900,
        "description": "Кресло-реклайнер с откидной спинкой и подставкой для ног.",
        "photo": None,
    },
    "armchair_eames": {
        "category": "armchairs",
        "name": "Кресло «Soft Line»",
        "price": 15600,
        "description": "Мягкое кресло для гостиной, ткань букле.",
        "photo": None,
    },
}


def format_price(value: int) -> str:
    return f"{value:,}".replace(",", " ") + f" {CURRENCY}"


def products_in_category(category: str) -> dict:
    return {pid: p for pid, p in PRODUCTS.items() if p["category"] == category}


def search_products(query: str) -> dict:
    """Поиск товара по названию или описанию (без учёта регистра)."""
    q = query.lower().strip()
    if len(q) < 2:
        return {}
    return {
        pid: p
        for pid, p in PRODUCTS.items()
        if q in p["name"].lower() or q in p["description"].lower()
    }
