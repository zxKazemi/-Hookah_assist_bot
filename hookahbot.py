import logging
import asyncio
import random
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import Message, CallbackQuery

BOT_TOKEN = "8410399550:AAEHi4Tax-2CGZuboDjsMavqShL9rXFlk1w"
logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

DATA_FILE = "hookah_places.json"

# ==============================
# БАЗА ЗНАНИЙ
# ==============================
BRANDS_DB = {
    "🟢 Лёгкие (Virginia)": "Starline, Element Воздух, Sebero Classic, Bliss, Spectrum Classic",
    "🟡 Средние (Burley)": "MustHave, Darkside Core, Element Вода, BlackBurn HiT, JENT, Overdose",
    "🔴 Крепкие (Dark)": "BlackBurn, Darkside Rare, Element Земля, Duft, Sebero Black, Deus",
    "🔥 Сигарные": "Bonche, Dogma, Jent Cigar",
    "🍃 Чайные (Бестабак)": "Chabacco, Brusko"
}

RECIPES = [
    {"name": "🍍 Тропический фреш", "recipe": "Манго + Ананас + Мята", "strength": "лёгкая", "cat": "fruit"},
    {"name": "🍊 Цитрус-микс", "recipe": "Апельсин + Грейпфрут + Лимон", "strength": "средняя", "cat": "fruit"},
    {"name": "🥭 Ананасовый бум", "recipe": "Ананас + Маракуйя + Базилик", "strength": "средняя", "cat": "fruit"},
    {"name": "🫐 Лесные ягоды", "recipe": "Черника + Малина + Земляника", "strength": "лёгкая", "cat": "berry"},
    {"name": "🍋 Кислый крыжовник", "recipe": "Крыжовник + Лимон + Мята", "strength": "средняя", "cat": "berry"},
    {"name": "🥛 Черничный йогурт", "recipe": "Черника + Сливки + Ваниль", "strength": "лёгкая", "cat": "berry"},
    {"name": "🍰 Лимонный пирог", "recipe": "Выпечка + Лимон + Корица", "strength": "средняя", "cat": "dessert"},
    {"name": "🍪 Овсяное печенье", "recipe": "Печенье + Банан + Корица", "strength": "лёгкая", "cat": "dessert"},
    {"name": "🍫 Шоколадный фондан", "recipe": "Шоколад + Сливки + Апельсин", "strength": "средняя", "cat": "dessert"},
]

DIAGNOSTICS = {
    "bitter": "🔥 **Горчит / Перегрев**\n\n1. Сними 1 уголь (оставь 2).\n2. Продуй кальян 3–4 сек.\n3. Сделай резкий короткий выдох (проливка шахты).\n4. Проверь, не прилип ли табак к калауду.\n5. Поставь калауд обратно, дай постоять без углей 1 минуту.",
    "no_smoke": "💨 **Мало дыма / Недогрев**\n\n1. Проверь герметичность (зажми шахту, потяни из шланга).\n2. Если всё герметично — обнови угли (3 шт 25 мм).\n3. Надень колпак на 3 минуты.\n4. Если плотная забивка — продуй внутрь, чтобы приподнять лист.",
    "overdose": "🤢 **Передоз / Плохо гостю**\n\n1. Немедленно сними чашу и прекрати курение.\n2. Открой окна, выведи человека на свежий воздух.\n3. Дай стакан воды или горячий сладкий чай.\n4. Проверь угли — они должны быть красными со всех сторон."
}

HOWTO = {
    "fruit": (
        "🍓 **Фруктовый / Ягодный микс**\n\n"
        "🔸 Табак: Вирджиния + лёгкий Берли\n"
        "🔸 Чаша: Турка (или Фанел, если есть)\n"
        "🔸 Забивка: Компот + колодец, отступ 1–2 мм\n"
        "🔸 Угли: 3 шт, прогрев 4–5 мин под колпаком\n"
        "🔸 Подача: «Сочный фруктовый микс, кури плавно»"
    ),
    "dessert": (
        "🍰 **Десерт / Выпечка**\n\n"
        "🔸 Табак: Кондитерка + плотный Берли\n"
        "🔸 Чаша: Турка (прямоток)\n"
        "🔸 Забивка: Слоистый пирог или компот, отступ 1 мм\n"
        "🔸 Угли: 3–4 шт, прогрев 6 мин под колпаком\n"
        "🔸 Подача: «Тёплый десерт, раскрывается к 20-й минуте»"
    ),
    "strong": (
        "🔥 **Крепкий / Сигарный**\n\n"
        "🔸 Табак: Сигарный лист или плотный Берли\n"
        "🔸 Чаша: Турка / Убивашка\n"
        "🔸 Забивка: Плотно, в касание или 0.5 мм отступ\n"
        "🔸 Угли: 4 шт, прогрев 7–8 мин под колпаком\n"
        "🔸 Подача: «Плотная мужская чаша, тяни аккуратно»"
    )
}

# ==============================
# ДАННЫЕ ЗАВЕДЕНИЙ
# ==============================
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

places_data = load_data()
user_session = {}  # {user_id: {"place": ..., "stage": ...}}

# ==============================
# КЛАВИАТУРЫ
# ==============================
def main_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🍓 Подобрать микс", callback_data="menu_mix")
    b.button(text="📦 Управление полкой", callback_data="menu_shelf")
    b.button(text="🛠 Диагностика", callback_data="menu_sos")
    b.button(text="📖 Справочник", callback_data="menu_brands")
    b.button(text="🧑‍🍳 Как забить?", callback_data="menu_howto")
    b.button(text="🎲 Случайный микс", callback_data="menu_generate")
    b.adjust(1)
    return b.as_markup()

def mix_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🍍 Фруктовые", callback_data="mix_fruit")
    b.button(text="🫐 Ягодные", callback_data="mix_berry")
    b.button(text="🍰 Десертные", callback_data="mix_dessert")
    b.button(text="🔙 В меню", callback_data="main_menu")
    b.adjust(1)
    return b.as_markup()

def sos_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🔥 Горчит", callback_data="sos_bitter")
    b.button(text="💨 Мало дыма", callback_data="sos_no_smoke")
    b.button(text="🤢 Передоз", callback_data="sos_overdose")
    b.button(text="🔙 В меню", callback_data="main_menu")
    b.adjust(1)
    return b.as_markup()

def howto_menu():
    b = InlineKeyboardBuilder()
    b.button(text="🍓 Фрукты/Ягоды", callback_data="howto_fruit")
    b.button(text="🍰 Десерт/Выпечка", callback_data="howto_dessert")
    b.button(text="🔥 Крепкий/Сигара", callback_data="howto_strong")
    b.button(text="🔙 В меню", callback_data="main_menu")
    b.adjust(1)
    return b.as_markup()

def shelf_menu():
    b = InlineKeyboardBuilder()
    b.button(text="📋 Показать полку", callback_data="shelf_show")
    b.button(text="➕ Добавить вкусы", callback_data="shelf_add")
    b.button(text="➖ Исключить вкусы", callback_data="shelf_remove")
    b.button(text="🔄 Сбросить полку", callback_data="shelf_reset")
    b.button(text="🔙 В меню", callback_data="main_menu")
    b.adjust(1)
    return b.as_markup()

def place_menu():
    b = InlineKeyboardBuilder()
    for place in places_data.keys():
        b.button(text=place, callback_data=f"place_{place}")
    b.button(text="➕ Новое заведение", callback_data="place_new")
    b.button(text="🔙 В меню", callback_data="main_menu")
    b.adjust(1)
    return b.as_markup()

# ==============================
# ФИЛЬТРАЦИЯ
# ==============================
def filter_by_shelf(recipes, shelf, excluded):
    if not shelf:
        return recipes
    result = []
    for r in recipes:
        ingredients = r["recipe"].replace(" + ", " ").split()
        if not any(ing not in shelf and ing not in excluded for ing in ingredients):
            result.append(r)
    return result

# ==============================
# ХЕНДЛЕРЫ
# ==============================
@dp.message(CommandStart())
async def cmd_start(message: Message):
    user_id = str(message.from_user.id)
    if user_id in user_session and "place" in user_session[user_id]:
        place = user_session[user_id]["place"]
        await message.answer(
            f"👋 С возвращением, мастер **{place}**!\n"
            f"Выбери действие:",
            reply_markup=main_menu()
        )
    else:
        await message.answer(
            "👋 **Привет, бро!**\n\n"
            "Выбери заведение, с которым работаешь сейчас, или создай новое:",
            reply_markup=place_menu()
        )

@dp.callback_query(F.data.startswith("place_"))
async def handle_place(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    if callback.data == "place_new":
        await callback.message.edit_text("📝 Напиши название нового заведения:")
        user_session[user_id] = {"stage": "new_place"}
        return
    place = callback.data.replace("place_", "")
    user_session[user_id] = {"place": place, "stage": "ready"}
    shelf = places_data.get(place, {}).get("shelf", [])
    await callback.message.edit_text(
        f"✅ Работаем с **{place}**\nНа полке {len(shelf)} позиций.\nВыбери действие:",
        reply_markup=main_menu()
    )

@dp.message()
async def handle_text(message: Message):
    user_id = str(message.from_user.id)
    text = message.text.strip()
    if user_id in user_session and user_session[user_id].get("stage") == "new_place":
        place = text.title()
        if place not in places_data:
            places_data[place] = {"shelf": [], "excluded": []}
            save_data(places_data)
        user_session[user_id] = {"place": place, "stage": "ready"}
        await message.answer(
            f"✅ Заведение **{place}** создано!\nТеперь управляй полкой через кнопки.",
            reply_markup=main_menu()
        )
        return
    await message.answer("Используй кнопки ниже 👇", reply_markup=main_menu())

# ==============================
# КНОПКИ МЕНЮ
# ==============================
@dp.callback_query(F.data == "main_menu")
async def go_main(callback: CallbackQuery):
    await callback.message.edit_text("🏠 Главное меню:", reply_markup=main_menu())

@dp.callback_query(F.data == "menu_mix")
async def show_mix_menu(callback: CallbackQuery):
    await callback.message.edit_text("🍓 Выбери категорию:", reply_markup=mix_menu())

@dp.callback_query(F.data.startswith("mix_"))
async def show_mixes(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    if user_id not in user_session or "place" not in user_session[user_id]:
        await callback.message.edit_text("Сначала выбери заведение через /start.")
        return
    place = user_session[user_id]["place"]
    shelf = places_data.get(place, {}).get("shelf", [])
    excluded = places_data.get(place, {}).get("excluded", [])

    cat = callback.data.split("_")[1]
    recipes = [r for r in RECIPES if r["cat"] == cat]
    available = filter_by_shelf(recipes, shelf, excluded)

    if not available:
        await callback.message.edit_text(
            "❌ Нет подходящих миксов.\nДобавь вкусы через кнопку 'Управление полкой'.",
            reply_markup=mix_menu()
        )
        return

    text = f"🎯 **{cat.capitalize()}:**\n\n"
    for r in available:
        text += f"🔸 **{r['name']}**\n{r['recipe']} ({r['strength']})\n\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data="menu_mix")
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=b.as_markup())

@dp.callback_query(F.data == "menu_generate")
async def gen_mix(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    if user_id not in user_session or "place" not in user_session[user_id]:
        await callback.message.edit_text("Сначала выбери заведение через /start.")
        return
    place = user_session[user_id]["place"]
    shelf = places_data.get(place, {}).get("shelf", [])
    excluded = places_data.get(place, {}).get("excluded", [])

    available = filter_by_shelf(RECIPES, shelf, excluded)
    if not available:
        await callback.message.edit_text("❌ Нет миксов. Добавь вкусы.", reply_markup=main_menu())
        return
    chosen = random.choice(available)
    text = f"🎲 **Случайный микс:**\n\n• **{chosen['name']}**\n• {chosen['recipe']}\n• Крепость: {chosen['strength']}"
    b = InlineKeyboardBuilder()
    b.button(text="🔄 Ещё", callback_data="menu_generate")
    b.button(text="🏠 Главная", callback_data="main_menu")
    b.adjust(1)
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=b.as_markup())

@dp.callback_query(F.data == "menu_shelf")
async def show_shelf_menu(callback: CallbackQuery):
    await callback.message.edit_text("📦 Управление полкой:", reply_markup=shelf_menu())

@dp.callback_query(F.data == "shelf_show")
async def show_shelf(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    if user_id not in user_session or "place" not in user_session[user_id]:
        await callback.message.edit_text("Сначала выбери заведение.")
        return
    place = user_session[user_id]["place"]
    shelf = places_data.get(place, {}).get("shelf", [])
    if not shelf:
        await callback.message.edit_text("📭 Полка пуста. Добавь вкусы.", reply_markup=shelf_menu())
    else:
        await callback.message.edit_text("📦 **Твоя полка:**\n" + "\n".join(f"• {i}" for i in shelf), reply_markup=shelf_menu())

@dp.callback_query(F.data == "shelf_add")
async def shelf_add(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    user_session[user_id] = {**user_session.get(user_id, {}), "stage": "add_flavors"}
    await callback.message.edit_text(
        "➕ **Напиши вкусы, которые нужно добавить.**\n"
        "Пример: Манго, Ананас, Малина\n\n"
        "После отправки вернусь в меню полки."
    )

@dp.callback_query(F.data == "shelf_remove")
async def shelf_remove(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    user_session[user_id] = {**user_session.get(user_id, {}), "stage": "remove_flavors"}
    await callback.message.edit_text(
        "➖ **Напиши вкусы, которые нужно исключить.**\n"
        "Пример: Манго, Ананас\n\n"
        "После отправки вернусь в меню полки."
    )

@dp.callback_query(F.data == "shelf_reset")
async def shelf_reset(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    if user_id not in user_session or "place" not in user_session[user_id]:
        await callback.message.edit_text("Сначала выбери заведение.")
        return
    place = user_session[user_id]["place"]
    if place in places_data:
        places_data[place]["shelf"] = []
        places_data[place]["excluded"] = []
        save_data(places_data)
    await callback.message.edit_text("🔄 Полка и исключения сброшены.", reply_markup=shelf_menu())

@dp.callback_query(F.data == "menu_sos")
async def show_sos(callback: CallbackQuery):
    await callback.message.edit_text("🛠 Выбери проблему:", reply_markup=sos_menu())

@dp.callback_query(F.data.startswith("sos_"))
async def handle_sos(callback: CallbackQuery):
    key = callback.data.split("_")[1]
    await callback.message.edit_text(f"🛠 **Решение:**\n\n{DIAGNOSTICS.get(key, 'Нет данных.')}", reply_markup=sos_menu())

@dp.callback_query(F.data == "menu_brands")
async def show_brands(callback: CallbackQuery):
    text = "📖 **Бренды по крепости:**\n\n"
    for cat, brands in BRANDS_DB.items():
        text += f"{cat}: {brands}\n"
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=main_menu())

@dp.callback_query(F.data == "menu_howto")
async def howto_start(callback: CallbackQuery):
    await callback.message.edit_text("🧑‍🍳 Выбери направление:", reply_markup=howto_menu())

@dp.callback_query(F.data.startswith("howto_"))
async def howto_result(callback: CallbackQuery):
    key = callback.data.split("_")[1]
    text = HOWTO.get(key, "Ошибка.")
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data="menu_howto")
    b.button(text="🏠 Главная", callback_data="main_menu")
    b.adjust(1)
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=b.as_markup())

# ==============================
# ОБРАБОТЧИК ВВОДА
# ==============================
@dp.message()
async def handle_flavors(message: Message):
    user_id = str(message.from_user.id)
    text = message.text.strip()
    if user_id not in user_session:
        await message.answer("Сначала выбери заведение через /start.")
        return

    stage = user_session[user_id].get("stage")
    place = user_session[user_id].get("place")
    if not place or not stage:
        await message.answer("Используй кнопки управления полкой.")
        return

    if stage in ["add_flavors", "remove_flavors"]:
        items = [w.strip().capitalize() for w in text.replace(",", " ").split() if w.strip()]
        if not items:
            await message.answer("❌ Список пуст. Напиши вкусы через запятую.")
            return

        if stage == "add_flavors":
            old = places_data[place]["shelf"]
            new_shelf = list(set(old + items))
            places_data[place]["shelf"] = new_shelf
            save_data(places_data)
            await message.answer(f"✅ Добавлено {len(items)} позиций. На полке {len(new_shelf)} вкусов.")
        else:
            shelf = places_data[place]["shelf"]
            excluded = places_data[place].get("excluded", [])
            removed = []
            for i in items:
                if i in shelf:
                    shelf.remove(i)
                    removed.append(i)
                if i not in excluded:
                    excluded.append(i)
            places_data[place]["excluded"] = excluded
            save_data(places_data)
            await message.answer(f"➖ Исключено: {', '.join(removed) if removed else 'ничего не найдено'}.")

        user_session[user_id]["stage"] = "ready"
        await message.answer("📦 Вернуться к управлению полкой:", reply_markup=shelf_menu())
    else:
        await message.answer("Используй кнопки меню 👇", reply_markup=main_menu())

# ==============================
# ЗАПУСК
# ==============================
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())