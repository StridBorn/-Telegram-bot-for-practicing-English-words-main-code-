import telebot
import sqlite3
import time
import settings
import threading
import random
import json

bot = telebot.TeleBot(settings.API_KEY)

base_local = threading.local()
reg_user_lock = threading.Lock()

user_reg = {}
lock = threading.Lock()

def update_dict(key, value):
    with lock:
        user_reg[key] = value

def get_connect():
    if not hasattr(base_local, 'conn'):
        base_local.conn = sqlite3.connect('data_base123987013.sdl')
        base_local.cur = base_local.conn.cursor()
        base_local.cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY, 
                name TEXT, 
                birthday_date TEXT, 
                datr TEXT,
                record INTEGER,
                score INTEGER,
                correct_answer TEXT, 
                user_answer TEXT
                )
            """
        )
        base_local.conn.commit()
    return base_local.conn, base_local.cur

def load_users():
    conn, cur = get_connect()
    cur.execute('SELECT * FROM users')
    return [user[0] for user in cur.fetchall()]

users = load_users()

@bot.message_handler(commands=['start'])
def hello_message(message):
    # Получение id пользователя.
    user_id = message.from_user.id
    global users

    if not user_id in users:
        # Вывод приветственного сообщения.
        mrk = telebot.types.InlineKeyboardMarkup()
        btn_register = telebot.types.InlineKeyboardButton('Регистрация', callback_data='register')
        mrk.row(btn_register)

        file = open('data/welcome_english_bot.jpg', 'rb')
        bot.send_photo(
            message.chat.id, file, caption='Привет! Этот бот представляет из себя тренажёр для запоминания английских слов.\n\nЧтобы начать пользоваться ботом, ты должен сначала зарегистрироваться!', reply_markup=mrk)

    elif user_id in users:
        if user_id == int(settings.ADMIN_ID):
            mrk = telebot.types.InlineKeyboardMarkup()
            btn_listusers = telebot.types.InlineKeyboardButton('Список пользователей', callback_data='listusers')
            mrk.row(btn_listusers)
            bot.send_message(message.chat.id, 'Здравствуйте! Чем хотите заняться сегодня?🧐', reply_markup=mrk)

        else:
            bot.send_message(message.chat.id, 'Здравствуйте! Чем хотите заняться сегодня?🧐')

@bot.message_handler(commands=['training_english_words'], func=lambda message: True)
def english_words_training(message):
    global users
    user_id = message.from_user.id
    if user_id in users:
        conn, cur = get_connect()
        with open('data/english_words.json', 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                items = random.choice(list(data.items()))
                list_en_words, list_all_en_words = [], []
                en_word, ru_trans = items
                list_en_words.append(ru_trans)
                for value in data.values():
                    list_all_en_words.append(value)
                list_all_en_words.remove(ru_trans)
                list_en_words.append(random.choice(list_all_en_words))
                list_en_words.append(random.choice(list_all_en_words))
                word1, word2, word3 = random.sample(list_en_words, 3)
                mrk = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
                mrk.add(
                telebot.types.KeyboardButton(word1),
                    telebot.types.KeyboardButton(word2),
                    telebot.types.KeyboardButton(word3)
                )
                cur.execute("UPDATE users SET correct_answer = ? WHERE user_id = ?", (ru_trans, user_id))
                conn.commit()
                bot.send_message(message.chat.id, f"Как переводится слово {en_word.lower()}?", reply_markup=mrk)
                bot.register_next_step_handler(message, examination)

            except sqlite3.Error as e:
                print(f"{e}")
    else:
        reaction_on_random_message(message)

def examination(message):
    user_id = message.from_user.id
    try:
        conn, cur = get_connect()
        cur.execute('SELECT record, correct_answer, score FROM users WHERE user_id = ?', (user_id,))
        datas = cur.fetchall()
        if message.text == datas[0][1]:
            cur.execute("UPDATE users SET score = ? WHERE user_id = ?", (datas[0][2] + 1, user_id))
            conn.commit()
            bot.send_message(message.chat.id, "🟢Верно!")
            english_words_training(message)
        elif message.text != datas[0][1]:
            if datas[0][0] < datas[0][2]:
                cur.execute("SELECT score FROM users WHERE user_id = ?", (user_id,))
                score = cur.fetchall()[0][0]
                cur.execute("UPDATE users SET record = ? WHERE user_id = ?", (score, user_id))
                conn.commit()
            bot.send_message(message.chat.id, f"🔴Не верно!\nТвой счёт: {datas[0][2]}\nВведите /training_english_words, чтобы начать заново", reply_markup=telebot.types.ReplyKeyboardRemove())
            cur.execute("UPDATE users SET score = ?, correct_answer = ? WHERE user_id = ?", (0, None, user_id))
            conn.commit()

    except sqlite3.Error as e:
        print(f"{e}")

@bot.message_handler(commands=['my_record'])
def send_record(message):
    global users
    user_id = message.from_user.id
    if user_id in users:
        try:
            conn, cur = get_connect()
            cur.execute("SELECT record FROM users WHERE user_id = ?", (user_id,))
            datas = cur.fetchall()
            bot.send_message(message.chat.id, f"🔥Ваш рекорд: {datas[0][0]}🔥")
        except sqlite3.Error as e:
            print(f"{e}")
    else:
        reaction_on_random_message(message)

@bot.message_handler(func=lambda message: True)
def reaction_on_random_message(message):
    global users
    user_id = message.from_user.id
    if user_id in users:
        bot.send_message(message.chat.id, "К сожалению, я не знаю такой команды😞")
    else:
        bot.send_message(message.chat.id, "Вы не можете пользоваться функциями бота, пока не зарегистрируетеся.\n\nВведите /start, чтобы получить уведомление с регистрацией")

@bot.callback_query_handler(
    func=lambda callback: callback.data == 'register' or callback.data == 'login' or callback.data == 'listusers')
def callback_complete(callback):
    if callback.data == 'register':
        bot.send_message(callback.message.chat.id, 'Введите имя для регистрации.')
        bot.register_next_step_handler(callback.message, add_name)

    elif callback.data == 'listusers':
        conn, cur = get_connect()

        cur.execute('SELECT * FROM users')
        users = cur.fetchall()

        info = ''
        for el in users:
            info += f'{el[0]}: {el[1]}, {el[2]}, {el[3]}'

        bot.send_message(callback.message.chat.id, info)

def add_name(message):
    user_id = message.chat.id
    try:
        name = message.text.strip()
    except AttributeError:
        bot.send_message(message.chat.id, "Отправьте текст")
    else:
        threading.Thread(target=update_dict, args=(user_id, name)).start()
        bot.send_message(message.chat.id, 'Введите свою дату рождения в формате:\nГГГГ-ММ-ДД')
        bot.register_next_step_handler(message, add_phonenumber)

def add_phonenumber(message):
    # Получение id пользователя.
    global user_reg
    user_id = message.from_user.id
    try:
        number = message.text.strip()

    except AttributeError:
        bot.send_message(message.chat.id, "Пожалуйста, отправьте дату рождения!")

    else:
        name = user_reg[user_id]
        send_data_to_admin(user_id, name, number)

def send_data_to_admin(user_id, name, number):
    text = f"ID пользователя: {user_id}\nИмя пользователя: {name}\nДата рождения: {number}"
    bot.send_message(settings.ADMIN_ID, text)

    mrk = telebot.types.InlineKeyboardMarkup()
    mrk.add(
        telebot.types.InlineKeyboardButton(
            "Одобрить✅", callback_data = "true_user_{}_{}".format(user_id, number)),
        telebot.types.InlineKeyboardButton(
            "Отклонить⛔️", callback_data = "false_user_{}_{}".format(user_id, number))
    )

    bot.send_message(settings.ADMIN_ID, "Добавить в базу данных данного пользователя?", reply_markup=mrk)

    bot.send_message(user_id, "Спасибо! Сообщение отправлено администратору.")

# Обработчик callback
@bot.callback_query_handler(func=lambda callback: True)

def admin_callback(callback):
    global user_reg
    user_id = callback.data.split("_")[-2]
    number = callback.data.split("_")[-1]
    name = user_reg[int(user_id)][0]

    if callback.data == "true_user_{}_{}".format(user_id, number):
        datr = time.strftime("%m/%d/%Y, %H:%M:%S")

        conn, cur = get_connect()

        cur.execute(
                "INSERT INTO users (user_id, name, birthday_date, datr, record, score, correct_answer, user_answer) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, name, number, datr, 0, 0, None, None)
        )
        conn.commit()

        users.append(int(user_id))
        bot.send_message(user_id, 'Благодарим за регистрацию! Можете пользоваться всеми функциями нашего бота.')

    elif callback.data == "false_user_{}_{}".format(user_id, number):
        bot.send_message(user_id, "Вам отказано в регистрации. Причина: некорректный номер.")

bot.polling(none_stop=True, interval=1, timeout=150, long_polling_timeout=200)