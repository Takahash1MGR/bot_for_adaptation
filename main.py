import telebot
import json
import time

from datetime import datetime, date
from telebot import types
from threading import Thread

bot = telebot.TeleBot ('%Тут пишем ТОКЕН бота%')
bird = 'https://yandex.ru/images/search?from=tabbar&img_url=https%3A%2F%2Fi.ytimg.com%2Fvi%2F88FlahMM0NE%2Fmaxresdefault.jpg&lr=43&pos=11&rpt=simage&text=козодой'
DATA_FILE = 'birthdays.json'
DATE = "%d.%m.%Y"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)


def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def correct_datetime(s):   
    try:
        dt = datetime.strptime(s, DATE)
        
        if dt  > datetime.today() or dt.year < 1900:
            return False
       
        
        return True
    except:
        return False
    

# Ежедневные Оповещения по умолчанию за 3 дня

def days_until_next_birthday(birth: date) -> int:
    
    today = date.today()
    b_month, b_day = birth.month, birth.day

    # Обработка 29 февраля для невисокосных лет: используем 28 февраля
    try:
        this_year_bday = date(today.year, b_month, b_day)
    except ValueError:
        this_year_bday = date(today.year, 2, 28)

    if this_year_bday >= today:
        return (this_year_bday - today).days

    next_year = today.year + 1
    try:
        next_year_bday = date(next_year, b_month, b_day)
    except ValueError:
        next_year_bday = date(next_year, 2, 28)

    return (next_year_bday - today).days

def make_notify_text(name: str, days_left: int) -> str:
    if days_left > 1:
        return f"Через {days_left} дня(ей) день рождения у {name}! 🎉"
    if days_left == 1:
        return f"Уже завтра день рождения у {name}! 🎉"
    if days_left == 0:
        return f"Сегодня день рождения у {name}! Поздравь именинника! 🥳"
    return ""

def check_and_notify():
    data = load_data()
    
    # перебираем всех владельцев списков
    for user_id, names_map in data.items():
       
        # перебираем всех именинников у данного пользователя
        for name, date_str in names_map.items():
            birth = datetime.strptime(date_str, DATE)
            if not birth:
                continue

            days_left = days_until_next_birthday(birth)
            if 0 <= days_left <= 3:
                text = make_notify_text(name, days_left)
                if text:
                    try:
                        bot.send_message(user_id, text)
                    except Exception:
                        pass


def daily_scheduler():
    while True:
        try:       
            check_and_notify()
            time.sleep(60)
        except Exception:
            time.sleep(60)

def start_notifier():
    t = Thread(target=daily_scheduler, daemon=True)
    t.start()


# СТАРТ
@bot.message_handler(commands=['start'])
def answer(message):
    markup = types.InlineKeyboardMarkup()
    btnURL = types.InlineKeyboardButton(text='инструкция', callback_data='help')
    markup.add(btnURL)

    bot.send_message(message.from_user.id, 'Приииииветик!\nДанный бот предназначен, чтобы ты никогда не забыл о днях рождениях ваших друзей, родных, и вообще кого угодно!\nНиже есть кнопочка о том как работает данный бот, Советую его прочесть :D', reply_markup= markup)

# Добавление
@bot.message_handler(commands=["add"])
def cmd_add(message):
    msg = bot.send_message(message.chat.id, "Введите Имя именинника:")
    bot.register_next_step_handler(msg, ask_birthday_name)

def ask_birthday_name(message):
    name = message.text.strip()
    if not name:
        retry = bot.send_message(message.chat.id, "Имя не должно быть пустым. Введите Имя именинника:")
        bot.register_next_step_handler(retry, ask_birthday_name)
        return

    prompt = bot.send_message(
        message.chat.id,
        "Введите дату рождения в формате ДД.ММ.ГГГГ (например 27.01.2000):"
    )
    bot.register_next_step_handler(prompt, ask_birthday_date, name)

def ask_birthday_date(message, name):
    date_text = message.text.strip()
    
    if not correct_datetime(date_text):
        retry = bot.send_message(
            message.chat.id,
            "Неверный формат. Введите дату как ДД.ММ.ГГГГ (например 27.01.2000):"
        )
        bot.register_next_step_handler(retry, ask_birthday_date, name)
        return

    user_id = str(message.from_user.id)
    data = load_data()
    user_dict = data.get(user_id, {})
    user_dict[name] = date_text
    data[user_id] = user_dict
    save_data(data)

    bot.send_message(
        message.chat.id,
        f"Сохранил: {name} — {date_text}"
    )
# Удаление
@bot.message_handler(commands=["delete"])
def cmd_delete(message):
    msg = bot.send_message(message.chat.id, "Введите Имя именинника для удаления даты:")
    bot.register_next_step_handler(msg, handle_delete_name)

def handle_delete_name(message):
    try:
        name = message.text.strip()
        if not name:
            retry = bot.send_message(message.chat.id, "Имя не должно быть пустым.\n\n Введите Имя именинника для удаления:")
            bot.register_next_step_handler(retry, handle_delete_name)
            return

        user_id = str(message.from_user.id)

        
        data = {}
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                content = f.read()
                if content.strip():
                    data = json.loads(content)
        except FileNotFoundError:
            data = {}
        except json.JSONDecodeError:
            data = {}

        user_dict = data.get(user_id, {})
        if name in user_dict:
            # Удаляем запись по имени
            del user_dict[name]
            save_data(data)
            bot.send_message(message.chat.id, f'Удалил запись для <<{name}>>')
        else:
            bot.send_message(message.chat.id, f'Запись для <<{name}>> не найдена')    
    except:
        bot.send_message(message.chat.id, f'Невереный формат ввода')

# вывод всех 
@bot.message_handler(commands=['all'])
def all_bdays(message):
    data = load_data()
    user_id = str(message.chat.id)
    
    user_data = data.get(user_id, {})
    print(user_data)
    if not user_data:
        bot.send_message(message.chat.id, 'Список именинников пуст')
    else:
        to_send = ''
        for name, date in user_data.items():
            to_send += f'{name} - {date}\n'
        bot.send_message(message.chat.id, to_send)

@bot.message_handler(commands=['help'])
def helper(message):
    text = 'Список команд:\n ' \
    '/help - выводит список команд\n' \
    '/add - добавить именинника: сначала вводи имя, после дату\n' \
    '/delete - удаляет запись именинника, нужно ввести имя\n' \
    '/all - посмотреть список всех именинников'
    bot.send_message(message.chat.id, text)
    return

# Каллбеки
@bot.callback_query_handler(func=lambda call: call.data == 'help')
def on_click_info(call):
    bot.answer_callback_query(call.id)
    helper(call.message)
    

start_notifier()
bot.infinity_polling() 

