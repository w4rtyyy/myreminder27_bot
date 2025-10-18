import telebot, threading, time, re, os
from datetime import datetime, timedelta
from flask import Flask
from threading import Thread

# 🔑 Подключаем токен
# Для Windows напрямую:
# bot = telebot.TeleBot("ВАШ_ТОКЕН")
# Для Replit через секреты:
bot = telebot.TeleBot("8357192177:AAGvwlMumbUzMwZ53lECQEsqx3iLNL7AbjY")

# Языки пользователей
user_lang = {}

# Склонение слов
def plural(n, forms):
    n = abs(n) % 100; n1 = n % 10
    if 10 < n < 20: return forms[2]
    if 1 < n1 < 5: return forms[1]
    if n1 == 1: return forms[0]
    return forms[2]

# Отправка напоминания
def set_reminder(chat_id, delay, text, lang):
    time.sleep(delay)
    messages = {'ru':f"🔔 Напоминание: {text}",
                'uk':f"🔔 Нагадування: {text}",
                'en':f"🔔 Reminder: {text}",
                'de':f"🔔 Erinnerung: {text}"}
    bot.send_message(chat_id, messages.get(lang,'🔔 Reminder: '+text))

# Команда /start
@bot.message_handler(commands=['start'])
def start(message):
    kb=telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add('🇬🇧 English','🇷🇺 Русский','🇺🇦 Українська','🇩🇪 Deutsch')
    bot.send_message(message.chat.id,"Выберите язык:",reply_markup=kb)

# Выбор языка
@bot.message_handler(func=lambda m: m.text in ['🇷🇺 Русский','🇺🇦 Українська','🇬🇧 English','🇩🇪 Deutsch'])
def lang_set(m):
    codes={'🇷🇺 Русский':'ru','🇺🇦 Українська':'uk','🇬🇧 English':'en','🇩🇪 Deutsch':'de'}
    user_lang[m.chat.id]=codes[m.text]
    greetings={'ru':"Привет! Напиши: через 5 минут тренировка",
               'uk':"Привіт! Напиши: через 5 хвилин тренування",
               'en':"Hi! Write: in 5 minutes workout",
               'de':"Hallo! Schreibe: in 5 Minuten Training"}
    bot.send_message(m.chat.id,greetings[codes[m.text]],reply_markup=telebot.types.ReplyKeyboardRemove())

# Обработка напоминаний
@bot.message_handler(func=lambda m: True)
def remind(m):
    lang=user_lang.get(m.chat.id,'ru'); t=m.text.lower()
    match=re.search(r"(через|in)\s*(\d+)\s*(секунд|секунды|секунду|минут|минуты|минуту|час|часа|часов|день|дня|дней|days?|hours?|minutes?|seconds?)", t)
    if not match: return bot.reply_to(m,{'ru':"Не понял время",'uk':"Не зрозумів час",'en':"I didn’t understand",'de':"Nicht verstanden"}[lang])
    n=int(match.group(2)); u=match.group(3); d=0
    if 'сек' in u or 'sec' in u: d=n; f=("секунду","секунды","секунд")
    elif 'мин' in u or 'min' in u: d=n*60; f=("минуту","минуты","минут")
    elif 'час' in u or 'hour' in u: d=n*3600; f=("час","часа","часов")
    elif 'д' in u or 'day' in u: d=n*86400; f=("день","дня","дней")
    else: return bot.reply_to(m,"Не понял единицу")
    t_text=re.sub(r"(через|in)\s*\d+\s*\S+\s*","",t).strip() or "ты просил напомнить!"
    time_str=(datetime.now()+timedelta(seconds=d)).strftime("%H:%M %d.%m")
    msgs={'ru':f"Окей! Напомню через {n} {plural(n,f)} — в {time_str} 🕒",
          'uk':f"Добре! Нагадаю через {n} {plural(n,f)} — о {time_str} 🕒",
          'en':f"Okay! I’ll remind you in {n} {u} — at {time_str} 🕒",
          'de':f"Okay! Ich erinnere dich in {n} {u} — um {time_str} 🕒"}
    bot.reply_to(m,msgs[lang])
    threading.Thread(target=set_reminder,args=(m.chat.id,d,t_text,lang)).start()

print("✅ Бот запущен!")

# Flask сервер для Replit 24/7
app=Flask('')
@app.route('/')
def home(): return "I'm alive"
Thread(target=lambda: app.run(host='0.0.0.0',port=8080)).start()

bot.infinity_polling()
