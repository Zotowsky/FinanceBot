import telebot
import sqlite3
from datetime import datetime

TOKEN = "8465419588:AAEwl84IDaGDQMZuVF4uD60ENhyPifLYZ-I"
bot = telebot.TeleBot(TOKEN)


exchange_rates = {
    "EUR": 1,
    "USD": 1.07,
    "AZN": 1.82,
    "RUB": 100
}


def init_db():
    conn = sqlite3.connect("finance.db")
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            balance REAL DEFAULT 0,
            currency TEXT DEFAULT 'EUR'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            type TEXT,
            category TEXT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect("finance.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, balance, currency FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def create_user(user_id, username):
    conn = sqlite3.connect("finance.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (id, username) VALUES (?, ?)", (user_id, username))
    conn.commit()
    conn.close()

def update_balance(user_id, amount, type_op):
    conn = sqlite3.connect("finance.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (amount, user_id))
    cursor.execute("INSERT INTO transactions (user_id, amount, type) VALUES (?, ?, ?)", (user_id, amount, type_op))
    conn.commit()
    conn.close()

def set_currency(user_id, new_currency):
    user = get_user(user_id)
    if not user:
        return False

    old_balance = user[2]
    old_currency = user[3]

    balance_in_eur = old_balance / exchange_rates[old_currency]
    new_balance = balance_in_eur * exchange_rates[new_currency]

    conn = sqlite3.connect("finance.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = ?, currency = ? WHERE id = ?", (new_balance, new_currency, user_id))
    conn.commit()
    conn.close()
    return True

@bot.message_handler(commands=["start"])
def start(message):
    create_user(message.from_user.id, message.from_user.username)
    bot.reply_to(message, "Привет! Я твой финансовый помощник 💰\n\nКоманды:\n/balance – проверить баланс\n/add X – добавить доход\n/spend X – потратить\n/setcurrency CUR – сменить валюту")

@bot.message_handler(commands=["balance"])
def balance(message):
    user = get_user(message.from_user.id)
    if user:
        balance, currency = user[2], user[3]
        bot.reply_to(message, f"Ваш баланс: {balance:.2f} {currency}")
    else:
        bot.reply_to(message, "Сначала введите /start")

@bot.message_handler(commands=["add"])
def add(message):
    try:
        amount = float(message.text.split()[1])
        update_balance(message.from_user.id, amount, "income")
        bot.reply_to(message, f"Добавлено +{amount:.2f}")
    except:
        bot.reply_to(message, "Используйте: /add 100")

@bot.message_handler(commands=["spend"])
def spend(message):
    try:
        amount = float(message.text.split()[1])
        update_balance(message.from_user.id, -amount, "expense")
        bot.reply_to(message, f"Потрачено -{amount:.2f}")
    except:
        bot.reply_to(message, "Используйте: /spend 50")

@bot.message_handler(commands=["setcurrency"])
def change_currency(message):
    try:
        new_currency = message.text.split()[1].upper()
        if new_currency not in exchange_rates:
            bot.reply_to(message, f"Поддерживаемые валюты: {', '.join(exchange_rates.keys())}")
            return
        success = set_currency(message.from_user.id, new_currency)
        if success:
            bot.reply_to(message, f"Валюта изменена на {new_currency}")
        else:
            bot.reply_to(message, "Сначала введите /start")
    except:
        bot.reply_to(message, "Используйте: /setcurrency USD")


if __name__ == "__main__":
    init_db()
    print("Бот запущен...")
    bot.polling(none_stop=True)
