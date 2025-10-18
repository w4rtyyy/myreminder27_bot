import telebot
import threading
import time
import re
import os
from datetime import datetime, timedelta
from telebot import types
from flask import Flask, request

# ===============================
# 🔑 Токен из переменных окружения
# ===============================
BOT_TOKEN = os.getenv("BOT_TOKEN")  # В Replit / Render нужно добавить в Secrets
bot = telebot.TeleBot(BOT_TOKEN)

# ===============================
# 🔹 Flask сервер для Replit/Render
# ===============================
app = Flask(__name__)

@app.route('/')
def index():
    return "✅ Telegram Reminder Bot is running!"

@app.route('/' + BOT_TOKEN, methods=['POST'])
def getMessage():
    json_str = request.get_data().decode('UTF-8')
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return '!', 200

@app.route("/setwebhook", methods=['GET'])
def set_webhook():
    bot.remove_webhook()
    bot.set_webhook(url=f"https://{os.getenv('REPL_SLUG')}.{os.getenv('REPL_OWNER')}.repl.co/{BOT_TOKEN}")
    return "Webhook set successfully!", 200

# ===============================
# 🔹 Основная логика бота
# ===============================
user_lang = {}
reminders = {}

def plural_form(number, forms):
    number = abs(number) % 100
    n1 = number % 10
    if 10 < number < 20:
        return forms[2]
    if 1 < n1 < 5:
        return forms[1]
    if n1 == 1:
        return forms[0]
    return forms[2]

def set_reminder(chat_id, delay, text):
    time.sleep(delay)
    bot.send_message(chat_id, f"🔔 {text}")
    if chat_id in reminders:
        reminders[chat_id] = [r for r in reminders[chat_id] if r["text"] != text]

@bot.message_handler(commands=['start'])
def start_message(message):
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")
    )
    markup.row(
        types.InlineKeyboardButton("🇺🇦 Українська", callback_data="lang_ua"),
        types.InlineKeyboardButton("🇩🇪 Deutsch", callback_data="lang_de")
    )
    bot.send_message(
        message.chat.id,
        "🌍 Выбери язык / Choose your language / Обери мову / Wähle eine Sprache:",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
def language_selected(call):
    lang = call.data.split("_")[1]
    user_lang[call.message.chat.id] = lang
    texts = {
        "en": "✅ Language set to English.\nType, for example:\n'in 5 minutes workout'",
        "ru": "✅ Язык установлен: Русский.\nНапиши, например:\n'через 5 минут тренировка'",
        "ua": "✅ Мову встановлено: Українська.\nНапиши, наприклад:\n'через 5 хвилин тренування'",
        "de": "✅ Sprache auf Deutsch gesetzt.\nSchreibe zum Beispiel:\n'in 5 Minuten Training'"
    }
    bot.edit_message_text(chat_id=call.message.chat.id,
                          message_id=call.message.message_id,
                          text=texts[lang])

@bot.message_handler(commands=['all'])
def show_all_reminders(message):
    chat_id = message.chat.id
    lang = user_lang.get(chat_id, "ru")
    if chat_id not in reminders or len(reminders[chat_id]) == 0:
        texts = {
            "ru": "У тебя нет активных напоминаний 📝",
            "en": "You have no active reminders 📝",
            "ua": "У тебе немає активних нагадувань 📝",
            "de": "Du hast keine aktiven Erinnerungen 📝"
        }
        bot.reply_to(message, texts[lang])
        return

    text_lines = []
    for r in reminders[chat_id]:
        time_str = r["time"].strftime("%H:%M %d.%m")
        text_lines.append(f"⏰ {r['text']} — {time_str}")
    bot.reply_to(message, "\n".join(text_lines))

@bot.message_handler(func=lambda message: True)
def reminder_handler(message):
    chat_id = message.chat.id
    lang = user_lang.get(chat_id, "ru")
    text = message.text.lower()

    patterns = {
        "ru": r"через (\d+)\s*(секунд|секунды|секунду|минут|минуты|минуту|час|часа|часов|день|дня|дней)",
        "en": r"in (\d+)\s*(second|seconds|minute|minutes|hour|hours|day|days)",
        "ua": r"через (\d+)\s*(секунд|секунди|секунду|хвилин|хвилини|хвилину|год|години|годин|день|дня|днів)",
        "de": r"in (\d+)\s*(Sekunde[n]?|Minute[n]?|Stunde[n]?|Tag[e]?)"
    }
    match = re.search(patterns[lang], text, re.IGNORECASE)
    if not match:
        return

    num = int(match.group(1))
    unit = match.group(2).lower()

    unit_map = {
        "ru": {'сек': 1, 'мин': 60, 'час': 3600, 'дн': 86400},
        "en": {'second': 1, 'minute': 60, 'hour': 3600, 'day': 86400},
        "ua": {'сек': 1, 'хв': 60, 'год': 3600, 'дн': 86400},
        "de": {'sekunde': 1, 'minute': 60, 'stunde': 3600, 'tag': 86400}
    }

    delay = 0
    for key, val in unit_map[lang].items():
        if key in unit:
            delay = num * val

    forms = ("секунду", "секунды", "секунд") if lang == "ru" else ("minute", "minutes", "minutes")
    correct_unit = plural_form(num, forms)

    reminder_text = re.sub(match.group(0), "", text).strip() or "🕒"
    remind_time = datetime.now() + timedelta(seconds=delay)
    formatted_time = remind_time.strftime("%H:%M %d.%m")

    if chat_id not in reminders:
        reminders[chat_id] = []
    reminders[chat_id].append({"text": reminder_text, "time": remind_time})

    bot.reply_to(message, f"✅ Напомню через {num} {correct_unit} — в {formatted_time}")
    threading.Thread(target=set_reminder, args=(chat_id, delay, reminder_text)).start()

# ===============================
# 🔹 Запуск Flask-сервера
# ===============================
if __name__ == "__main__":
    print("✅ Bot is running 24/7 on Replit or Render!")
    app.run(host="0.0.0.0", port=8080)
