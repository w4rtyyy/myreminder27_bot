import telebot
import threading
import time
import re
from datetime import datetime, timedelta
from telebot import types

# 🔑 Вставь свой токен
bot = telebot.TeleBot("8357192177:AAGvwlMumbUzMwZ53lECQEsqx3iLNL7AbjY")

# 🔹 Словари для хранения языка и напоминаний пользователя
user_lang = {}
reminders = {}

# 🔹 Функция склонения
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

# 🔹 Функция напоминания
def set_reminder(chat_id, delay, text):
    time.sleep(delay)
    bot.send_message(chat_id, f"🔔 {text}")
    # Удаляем сработавшее напоминание
    if chat_id in reminders:
        reminders[chat_id] = [r for r in reminders[chat_id] if r["text"] != text]

# 🔹 /start — выбор языка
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

# 🔹 Выбор языка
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

# 🔹 Команда для просмотра всех напоминаний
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

# 🔹 Основная логика напоминаний
@bot.message_handler(func=lambda message: True)
def reminder_handler(message):
    chat_id = message.chat.id
    lang = user_lang.get(chat_id, "ru")  # по умолчанию русский
    text = message.text.lower()

    match = None
    if lang == "ru":
        match = re.search(r"через (\d+)\s*(секунд|секунды|секунду|минут|минуты|минуту|час|часа|часов|день|дня|дней)", text)
    elif lang == "en":
        match = re.search(r"in (\d+)\s*(second|seconds|minute|minutes|hour|hours|day|days)", text)
    elif lang == "ua":
        match = re.search(r"через (\d+)\s*(секунд|секунди|секунду|хвилин|хвилини|хвилину|год|години|годин|день|дня|днів)", text)
    elif lang == "de":
        match = re.search(r"in (\d+)\s*(Sekunde[n]?|Minute[n]?|Stunde[n]?|Tag[e]?)", text, re.IGNORECASE)

    if not match:
        return

    num = int(match.group(1))
    unit = match.group(2).lower()

    # 🔹 Определяем задержку и формы единиц
    if lang == "ru":
        if 'сек' in unit:
            delay = num
            forms = ("секунду", "секунды", "секунд")
        elif 'мин' in unit:
            delay = num * 60
            forms = ("минуту", "минуты", "минут")
        elif 'час' in unit:
            delay = num * 3600
            forms = ("час", "часа", "часов")
        elif 'дн' in unit or 'ден' in unit:
            delay = num * 86400
            forms = ("день", "дня", "дней")
    elif lang == "en":
        if 'second' in unit:
            delay = num
            forms = ("second", "seconds", "seconds")
        elif 'minute' in unit:
            delay = num * 60
            forms = ("minute", "minutes", "minutes")
        elif 'hour' in unit:
            delay = num * 3600
            forms = ("hour", "hours", "hours")
        elif 'day' in unit:
            delay = num * 86400
            forms = ("day", "days", "days")
    elif lang == "ua":
        if 'сек' in unit:
            delay = num
            forms = ("секунду", "секунди", "секунд")
        elif 'хв' in unit:
            delay = num * 60
            forms = ("хвилину", "хвилини", "хвилин")
        elif 'год' in unit:
            delay = num * 3600
            forms = ("годину", "години", "годин")
        elif 'дн' in unit:
            delay = num * 86400
            forms = ("день", "дня", "днів")
    elif lang == "de":
        if 'sekunde' in unit:
            delay = num
            forms = ("Sekunde", "Sekunden", "Sekunden")
        elif 'minute' in unit:
            delay = num * 60
            forms = ("Minute", "Minuten", "Minuten")
        elif 'stunde' in unit:
            delay = num * 3600
            forms = ("Stunde", "Stunden", "Stunden")
        elif 'tag' in unit:
            delay = num * 86400
            forms = ("Tag", "Tage", "Tage")

    correct_unit = plural_form(num, forms)
    reminder_text = re.sub(match.group(0), "", text).strip()
    if not reminder_text:
        reminder_text = {
            "ru": "ты просил напомнить об этом!",
            "en": "you asked me to remind you!",
            "ua": "ти просив нагадати про це!",
            "de": "du hast mich gebeten, dich daran zu erinnern!"
        }[lang]

    # 🔹 Формат времени уведомления
    remind_time = datetime.now() + timedelta(seconds=delay)
    formatted_time = remind_time.strftime("%H:%M %d.%m")

    # 🔹 Сохраняем напоминание
    if chat_id not in reminders:
        reminders[chat_id] = []
    reminders[chat_id].append({
        "text": reminder_text,
        "time": remind_time
    })

    # 🔹 Сообщение на выбранном языке
    texts = {
        "ru": f"Окей! Напомню через {num} {correct_unit} — в {formatted_time} 🕒",
        "en": f"Okay! I will remind you in {num} {correct_unit} — at {formatted_time} 🕒",
        "ua": f"Добре! Нагадую через {num} {correct_unit} — о {formatted_time} 🕒",
        "de": f"Okay! Ich erinnere dich in {num} {correct_unit} — um {formatted_time} 🕒"
    }

    bot.reply_to(message, texts[lang])
    threading.Thread(target=set_reminder, args=(chat_id, delay, reminder_text)).start()

# 🔹 Запуск бота
print("✅ Бот запущен и готов к работе!")
bot.infinity_polling(skip_pending=True)
