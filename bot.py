from telegram import Update, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import requests
from gtts import gTTS
import os

# API KEYS
BOT_TOKEN = "8467107981:AAET-L1Vv16WZFHHMqBcqo8rzgaA6ZHLzFQ"
WEATHER_API_KEY = "8cb5c8193ede93151ac4a4a2f6521c73"
NEWS_API_KEY = "b120d0d4f29d446aa4fa6abf3c64c6d3"

# Fix Cities
CITIES = {
    "Barhara Ganj": {"lat": 26.9, "lon": 83.5},
    "Padrauna": {"lat": 26.74, "lon": 83.98},
    "Dandopur": {"lat": 26.73, "lon": 83.89}
}

# Permanent Keyboard
keyboard = [
    [KeyboardButton("Barhara Ganj"), KeyboardButton("Padrauna")],
    [KeyboardButton("Dandopur")],
    [KeyboardButton("📍 Current Location", request_location=True)]
]
reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

# /start Command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🙏 मुझे अमित ने बनाया है।\nकृपया शहर चुनें या 📍 Current Location भेजें:",
        reply_markup=reply_markup
    )

# Voice Response
async def speak_and_send(update, text):
    try:
        tts = gTTS("मुझे अमित ने बनाया है। " + text, lang='hi')
        tts.save("voice.mp3")
        with open("voice.mp3", "rb") as audio:
            await update.message.reply_voice(audio)
        os.remove("voice.mp3")
    except Exception as e:
        print("Voice Error:", e)

# Handle Location
async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("📍 Location received")
    lat = update.message.location.latitude
    lon = update.message.location.longitude
    await send_weather_and_news(update, lat, lon, "आपके स्थान")

# Handle Text (City or Question)
async def handle_city_or_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    lower = text.lower()

    if "बारिश" in lower or "barish" in lower or "मौसम" in lower:
        lat = CITIES["Barhara Ganj"]["lat"]
        lon = CITIES["Barhara Ganj"]["lon"]
        await send_weather_and_news(update, lat, lon, "Barhara Ganj")
        return

    if text in CITIES:
        lat = CITIES[text]["lat"]
        lon = CITIES[text]["lon"]
        await send_weather_and_news(update, lat, lon, text)
    else:
        await update.message.reply_text("⚠️ कृपया ऊपर से शहर चुनें या 📍 Location भेजें।", reply_markup=reply_markup)

# Weather + News
async def send_weather_and_news(update: Update, lat, lon, label):
    try:
        # Weather
        w_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric&lang=hi"
        w_data = requests.get(w_url).json()

        if w_data.get("cod") != 200:
            await update.message.reply_text("❌ मौसम जानकारी नहीं मिल सकी।", reply_markup=reply_markup)
            return

        desc = w_data["weather"][0]["description"]
        temp = w_data["main"]["temp"]
        main_weather = w_data["weather"][0]["main"]
        sunrise_ts = w_data["sys"]["sunrise"]
        sunset_ts = w_data["sys"]["sunset"]
        now_ts = w_data["dt"]

        is_day = sunrise_ts < now_ts < sunset_ts
        day_night_text = "🌞 अभी दिन है।" if is_day else "🌙 अभी रात है।"

        rain = "rain" in main_weather.lower() or "बारिश" in desc
        rain_info = "🌧 हां, आज बारिश होने की संभावना है।" if rain else "☀️ नहीं, आज बारिश की संभावना नहीं है।"

        weather_text = f"📍 {label} का मौसम:\n🌤 {desc}\n🌡 तापमान: {temp}°C\n{day_night_text}\n{rain_info}"

        # News
        n_url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={NEWS_API_KEY}"
        n_data = requests.get(n_url).json()
        news_list = []

        if n_data.get("status") == "ok":
            articles = n_data["articles"][:3]
            news_list = [a["title"].replace("प्रधानमंत्री", "Amit bhai") for a in articles]
            news_text = "\n\n📰 आज की खबरें:\n" + "\n".join(f"- {n}" for n in news_list)
        else:
            news_text = "\n\n❌ खबरें नहीं मिल सकीं।"

        await update.message.reply_text(weather_text + news_text, reply_markup=reply_markup)

        # Voice Response
        voice_msg = f"{label} का मौसम {desc} है, तापमान {int(temp)} डिग्री है। "
        voice_msg += "अभी दिन है। " if is_day else "अभी रात है। "
        voice_msg += "आज बारिश होगी।" if rain else "आज बारिश नहीं होगी।"
        if news_list:
            voice_msg += " आज की खबरें हैं: " + ", ".join(news_list)

        await speak_and_send(update, voice_msg)

    except Exception as e:
        print("Error:", e)
        await update.message.reply_text("⚠️ डेटा लाने में दिक्कत आ रही है।", reply_markup=reply_markup)

# Run App
if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.LOCATION, handle_location))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_city_or_question))
    print("✅ Bot चालू है...")
    app.run_polling() 
