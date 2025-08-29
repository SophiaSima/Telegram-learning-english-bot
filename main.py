import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_
from create_db import create_session, create_database
from models import User, UserWords, Dictionary
from config import BOT_TOKEN

engine, Session = create_session()
create_database()

# Функция проверки существования пользователя в базе данных
def check_user_exists(user_id: str) -> bool:
    with Session() as session:
        user = session.query(User).filter_by(telegram_id=user_id).first()
        return user is not None

# Функци сохранения данных пользователя в базу данных
def save_user(user):
    with Session() as session:
        session.add(user)
        session.commit()

# Функция сохранения слова 
def save_word(word):
    with Session() as session:
        session.add(word)
        session.commit()

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    # Получаем данные пользователя
    uid = str(update.message.from_user.id)
    user_name_db = str(update.message.from_user.name)
    first_name_db = str(update.message.from_user.first_name)
    last_name_db = str(update.message.from_user.last_name)
    user = User(
        telegram_id = uid,
        user_name = user_name_db,
        first_name = first_name_db,
        last_name = last_name_db
    )

    if not check_user_exists(uid):
        save_user(user)

    await update.message.reply_text(f"Привет, {first_name_db}! Я бот для изучения английских слов. Используй /test, /add или /delete.")


# Тестирование
async def test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Получаем 4 рандомных строки из словаря
    with Session() as session:
        random_ids_query = select(Dictionary.id).order_by(func.random()).limit(4)
        random_rows = session.query(Dictionary).filter(Dictionary.id.in_(random_ids_query))
    
    # Сохраняем отдельно русские и английские слова
    options_ru = []
    options_en = []
    for row in random_rows:
        options_ru.append(row.word_ru)
        options_en.append(row.word_en)

    # Выбираем пару для теста
    options_ru_answ = options_ru[0]
    options_en_answ = options_en[0]

    # Перемешиваем ответы
    random.shuffle(options_ru)

    keyboard = [
        [InlineKeyboardButton(option, callback_data=f"answer_{options_ru_answ == option}_{options_en_answ}_{options_ru_answ}")]
        for option in options_ru
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(f"Как переводится слово: *{options_en_answ}*", parse_mode="Markdown")
    await update.message.reply_text("Выбери правильный перевод:", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data.split("_")
    is_correct = data[1] == "True"
    word_en = data[2]
    word_ru = data[3]

    if is_correct:
        await query.edit_message_text(text=f"✅ Правильно! *{word_en}* — {word_ru}", parse_mode="Markdown")
    else:
        await query.edit_message_text(text=f"❌ Неправильно. Попробуй ещё раз.\nСлово: *{word_en}*",
                                      parse_mode="Markdown")
        
        # Выбираем 3 новых варинта ответов для прежнего слова
        with Session() as session:
            random_ids_query = select(Dictionary.id).order_by(func.random()).limit(3)
            random_rows = session.query(Dictionary).filter(Dictionary.id.in_(random_ids_query))

        options_ru = []
        options_ru.append(word_ru)
        for row in random_rows:
            options_ru.append(row.word_ru)

        keyboard = [
            [InlineKeyboardButton(option, callback_data=f"answer_{word_ru == option}_{word_en}_{word_ru}")]
            for option in options_ru
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text("Выбери правильный перевод:", reply_markup=reply_markup)


# Добавление слова
async def add_word_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введите слово и его перевод через пробел (например: cat кошка):")


async def handle_new_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.message.from_user.id)
    try:
        en, ru = update.message.text.split()
        user_word = UserWords(
            user_id = uid,
            word_en = en,
            word_ru = ru
        )

        if not check_user_exists(uid):
            user = User(
                telegram_id = uid,
                user_name = str(update.message.from_user.name),
                first_name = str(update.message.from_user.first_name),
                last_name = str(update.message.from_user.last_name)
            )
            save_user(user)

        save_word(user_word)

        await update.message.reply_text(f"✅ Слово '{en}' добавлено в вашу базу.")
    except ValueError:
        await update.message.reply_text("❌ Неправильный формат. Попробуйте ещё раз.")

# Удаление слова
async def delete_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.message.from_user.id)

    with Session() as session:
        user_words = session.query(UserWords.word_en, UserWords.word_ru).filter_by(user_id=uid).all()
        user_words_len = session.query(UserWords).filter_by(user_id=uid).count()

    if user_words_len == 0:
        await update.message.reply_text("У вас нет слов для удаления.")
        return

    keyboard = [[InlineKeyboardButton(word[0], callback_data=f"delete_{word[0]}")] for word in user_words]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Выберите слово для удаления:", reply_markup=reply_markup)


async def delete_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    word_to_del = query.data.split("_")[1]
    uid = str(query.from_user.id)

    with Session() as session:
        session.query(UserWords).filter(and_(UserWords.word_en.ilike(word_to_del), UserWords.user_id==uid)).delete()
        session.commit()

    await query.edit_message_text(text=f"✅ Слово '{word_to_del}' удалено.")


# Основная функция
def run_bot():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("test", test))
    app.add_handler(CommandHandler("add", add_word_start))
    app.add_handler(CommandHandler("delete", delete_word))

    app.add_handler(CallbackQueryHandler(button_handler, pattern=r"^answer_"))
    app.add_handler(CallbackQueryHandler(delete_button_handler, pattern=r"^delete_"))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_new_word))

    print("Бот запущен...")
    app.run_polling()

if __name__ == '__main__':
    run_bot()