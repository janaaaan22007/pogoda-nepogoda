import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
import httpx
from config import BOT_TOKEN, WEATHER_API_KEY

WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

POPULAR_CITIES = [
    ("🏙 Москва", "Moscow"),
    ("🌊 Санкт-Петербург", "Saint Petersburg"),
    ("🌲 Новосибирск", "Novosibirsk"),
    ("🌞 Краснодар", "Krasnodar"),
    ("🏔 Екатеринбург", "Yekaterinburg"),
    ("🌅 Владивосток", "Vladivostok"),
    ("🎭 Казань", "Kazan"),
    ("🌙 Уфа", "Ufa"),
    ("⚓ Нижний Новгород", "Nizhny Novgorod"),
    ("🏛 Самара", "Samara"),
]


def get_clothing_advice(temp: float, weather_id: int, wind_speed: float, humidity: int) -> str:
    advice = []

    if temp <= -20:
        advice.append("🧥 Очень сильный мороз! Надевайте пуховик или шубу.")
        advice.append("🧣 Обязательно шарф, шапка-ушанка и тёплые варежки.")
        advice.append("👢 Зимние сапоги или ботинки на меху.")
        advice.append("🧤 Термобельё — обязательно!")
    elif temp <= -10:
        advice.append("🧥 Сильный мороз — нужен тёплый зимний пуховик.")
        advice.append("🧣 Шарф, шапка и перчатки обязательны.")
        advice.append("👢 Тёплые зимние сапоги или ботинки.")
        advice.append("🧤 Рекомендуется термобельё.")
    elif temp <= 0:
        advice.append("🧥 Холодно — надевайте зимнее пальто или пуховик.")
        advice.append("🧣 Шарф и шапка будут очень кстати.")
        advice.append("👟 Утеплённая обувь или сапоги.")
    elif temp <= 8:
        advice.append("🧥 Прохладно — подойдёт плотная куртка или пальто.")
        advice.append("🧤 Лёгкие перчатки не помешают.")
        advice.append("👟 Закрытая обувь.")
    elif temp <= 15:
        advice.append("🧣 Прохладный день — лёгкая куртка или джинсовка.")
        advice.append("👕 Можно надеть свитер или толстовку.")
        advice.append("👟 Закрытая обувь.")
    elif temp <= 20:
        advice.append("👕 Комфортная температура — футболка или рубашка.")
        advice.append("🧥 Возьмите лёгкую куртку на случай вечерней прохлады.")
        advice.append("👟 Кроссовки или лёгкая обувь.")
    elif temp <= 26:
        advice.append("☀️ Тепло! Футболка и лёгкие брюки или шорты.")
        advice.append("👒 Солнцезащитные очки пригодятся.")
        advice.append("👟 Лёгкие кроссовки или мокасины.")
    elif temp <= 32:
        advice.append("🌞 Жарко! Лёгкая одежда из натуральных тканей.")
        advice.append("🩳 Шорты и майка — идеальный вариант.")
        advice.append("🕶 Обязательно солнцезащитные очки и головной убор.")
        advice.append("🥤 Пейте больше воды!")
    else:
        advice.append("🔥 Очень жарко! Надевайте максимально лёгкую одежду.")
        advice.append("🩱 Светлые тона отражают солнце — предпочтительны.")
        advice.append("🕶 Головной убор и очки — обязательно!")
        advice.append("🥤 Берите воду и старайтесь находиться в тени.")

    if wind_speed >= 10:
        advice.append("💨 Сильный ветер — одежда с ветрозащитой будет в самый раз.")
    elif wind_speed >= 6:
        advice.append("🌬 Ветрено — рекомендуем ветровку или куртку.")

    if 200 <= weather_id < 300:
        advice.append("⛈ Гроза! Возьмите зонт и избегайте открытых мест.")
    elif 300 <= weather_id < 500:
        advice.append("🌦 Морось — лёгкий зонт не помешает.")
    elif 500 <= weather_id < 600:
        advice.append("☔ Дождь — обязательно зонт или дождевик!")
        advice.append("👢 Водонепроницаемая обувь будет кстати.")
    elif 600 <= weather_id < 700:
        advice.append("❄️ Снегопад — тёплая и водоотталкивающая одежда.")

    if humidity >= 80 and temp >= 22:
        advice.append("💧 Высокая влажность — одежда из натуральных тканей (хлопок, лён).")

    return "\n".join(f"  {a}" for a in advice)


async def fetch_weather(city: str) -> dict | None:
    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "ru",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            resp = await client.get(WEATHER_URL, params=params)
            if resp.status_code == 200:
                return resp.json()
            return None
        except httpx.RequestError as e:
            logger.error("Ошибка запроса: %s", e)
            return None


def format_weather_message(data: dict) -> str:
    city_name = data["name"]
    country = data["sys"]["country"]
    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]
    description = data["weather"][0]["description"].capitalize()
    weather_id = data["weather"][0]["id"]
    wind_speed = data["wind"]["speed"]
    pressure = data["main"]["pressure"]

    icon_code = data["weather"][0]["icon"]
    weather_icon = {
        "01": "☀️", "02": "🌤", "03": "☁️", "04": "☁️",
        "09": "🌧", "10": "🌦", "11": "⛈", "13": "❄️", "50": "🌫",
    }.get(icon_code[:2], "🌡")

    advice = get_clothing_advice(temp, weather_id, wind_speed, humidity)

    return (
        f"{weather_icon} <b>Погода в {city_name}, {country}</b>\n"
        f"{'─' * 30}\n"
        f"🌡 Температура: <b>{temp:.1f}°C</b> (ощущается как {feels_like:.1f}°C)\n"
        f"🌥 Описание: {description}\n"
        f"💧 Влажность: {humidity}%\n"
        f"💨 Ветер: {wind_speed} м/с\n"
        f"📊 Давление: {pressure} гПа\n"
        f"{'─' * 30}\n"
        f"👗 <b>Советы по одежде:</b>\n"
        f"{advice}\n"
    )


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏙 Выбрать популярный город", callback_data="popular")],
        [InlineKeyboardButton("✏️ Ввести город вручную", callback_data="manual")],
    ])


def popular_cities_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for i in range(0, len(POPULAR_CITIES), 2):
        row = [
            InlineKeyboardButton(label, callback_data=f"city:{city}")
            for label, city in POPULAR_CITIES[i:i+2]
        ]
        buttons.append(row)
    buttons.append([InlineKeyboardButton("◀️ Назад", callback_data="back")])
    return InlineKeyboardMarkup(buttons)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 <b>Привет! Я бот погоды и советов по одежде.</b>\n\n"
        "Расскажу о погоде и подскажу, что надеть! 🌤\n\n"
        "Выберите действие:",
        parse_mode="HTML",
        reply_markup=main_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "ℹ️ <b>Как пользоваться:</b>\n\n"
        "• Нажмите <b>«Выбрать популярный город»</b>\n"
        "• Или нажмите <b>«Ввести город вручную»</b>\n"
        "• Или просто напишите название города\n\n"
        "/start — главное меню\n"
        "/help — справка",
        parse_mode="HTML",
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "popular":
        await query.edit_message_text(
            "🏙 <b>Выберите город:</b>",
            parse_mode="HTML",
            reply_markup=popular_cities_keyboard(),
        )

    elif data == "manual":
        context.user_data["awaiting_city"] = True
        await query.edit_message_text(
            "✏️ Введите название города (на русском или английском):\n\n"
            "Например: <i>Казань</i> или <i>London</i>",
            parse_mode="HTML",
        )

    elif data.startswith("city:"):
        city = data.split(":", 1)[1]
        await query.edit_message_text(
            f"⏳ Получаю погоду для <b>{city}</b>...", parse_mode="HTML"
        )
        weather_data = await fetch_weather(city)
        if weather_data:
            msg = format_weather_message(weather_data)
            await query.edit_message_text(
                msg,
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Обновить", callback_data=f"city:{city}")],
                    [InlineKeyboardButton("◀️ В меню", callback_data="back_main")],
                ]),
            )
        else:
            await query.edit_message_text(
                "❌ Не удалось получить погоду. Попробуйте снова.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ В меню", callback_data="back_main")]
                ]),
            )

    elif data == "back":
        await query.edit_message_text(
            "Выберите действие:", reply_markup=main_keyboard()
        )

    elif data == "back_main":
        await query.edit_message_text(
            "👋 <b>Главное меню</b>\n\nВыберите действие:",
            parse_mode="HTML",
            reply_markup=main_keyboard(),
        )


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    city = update.message.text.strip()
    if not city:
        return

    await update.message.reply_text(
        f"⏳ Получаю погоду для <b>{city}</b>...", parse_mode="HTML"
    )
    context.user_data["awaiting_city"] = False

    weather_data = await fetch_weather(city)
    if weather_data:
        msg = format_weather_message(weather_data)
        city_en = weather_data["name"]
        await update.message.reply_text(
            msg,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Обновить", callback_data=f"city:{city_en}")],
                [InlineKeyboardButton("◀️ В меню", callback_data="back_main")],
            ]),
        )
    else:
        await update.message.reply_text(
            f"❌ Город <b>«{city}»</b> не найден.\n\n"
            "Проверьте написание и попробуйте снова.",
            parse_mode="HTML",
            reply_markup=main_keyboard(),
        )


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    logger.info("Бот запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()