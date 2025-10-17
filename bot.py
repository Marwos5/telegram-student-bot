import random
import logging
import json
import os
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Токен бота
BOT_TOKEN = "8351671537:AAGw25ZtCm64pBNzNk5EFyH2l2tntqmSMO8"

# Файл для сохранения данных
DATA_FILE = "students_data.json"

# Состояния для ConversationHandler
ADD_STUDENT = 1


# Загрузка данных всех пользователей из файла
def load_all_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, Exception) as e:
            logging.error(f"Ошибка загрузки данных: {e}")
            return {}
    return {}


# Сохранение данных всех пользователей в файл
def save_all_data(all_data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logging.error(f"Ошибка сохранения данных: {e}")


# Получение списка учеников для конкретного пользователя
def get_user_students(user_id):
    all_data = load_all_data()
    return all_data.get(str(user_id), [])


# Сохранение списка учеников для конкретного пользователя
def save_user_students(user_id, students):
    all_data = load_all_data()
    all_data[str(user_id)] = students
    save_all_data(all_data)


# Создание клавиатуры с кнопками
def get_main_keyboard():
    keyboard = [
        [KeyboardButton("📝 Добавить ученика"), KeyboardButton("📋 Список учеников")],
        [KeyboardButton("🎲 Выбрать случайного"), KeyboardButton("❌ Удалить ученика")],
        [KeyboardButton("🗑️ Очистить список"), KeyboardButton("📊 Количество")],
        [KeyboardButton("ℹ️ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, input_field_placeholder="Выберите действие...")


# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_text = f"""
👋 Привет, {user.first_name}! Я бот для выбора случайного ученика.

📚 У каждого пользователя свой собственный список учеников!

🎛️ **Используй кнопки ниже для управления:**"""

    await update.message.reply_text(welcome_text, reply_markup=get_main_keyboard())


# Обработка кнопки "📝 Добавить ученика"
async def add_student_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✏️ Введите имя ученика которого хотите добавить:")
    return ADD_STUDENT


# Обработка ввода имени ученика
async def process_student_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    student_name = update.message.text.strip()

    if not student_name:
        await update.message.reply_text("❌ Имя ученика не может быть пустым!", reply_markup=get_main_keyboard())
        return ConversationHandler.END

    if student_name in students_list:
        await update.message.reply_text(f"❌ Ученик '{student_name}' уже есть в вашем списке!",
                                        reply_markup=get_main_keyboard())
        return ConversationHandler.END

    students_list.append(student_name)
    save_user_students(user_id, students_list)
    await update.message.reply_text(
        f"✅ Ученик '{student_name}' добавлен в ваш список!\n📊 Всего учеников: {len(students_list)}",
        reply_markup=get_main_keyboard()
    )
    return ConversationHandler.END


# Отмена диалога
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Добавление ученика отменено.", reply_markup=get_main_keyboard())
    return ConversationHandler.END


# Обработка кнопки "📋 Список учеников"
async def show_list_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    if not students_list:
        await update.message.reply_text("📝 Ваш список учеников пуст!", reply_markup=get_main_keyboard())
        return

    list_text = f"📋 Ваш список учеников (всего: {len(students_list)}):\n\n"
    list_text += "\n".join([f"{i + 1}. {name}" for i, name in enumerate(students_list)])

    await update.message.reply_text(list_text, reply_markup=get_main_keyboard())


# Обработка кнопки "🎲 Выбрать случайного"
async def choose_student_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    if not students_list:
        await update.message.reply_text(
            "❌ Ваш список учеников пуст! Добавьте учеников с помощью кнопки '📝 Добавить ученика'",
            reply_markup=get_main_keyboard())
        return

    chosen_student = random.choice(students_list)
    await update.message.reply_text(f"🎉 Случайно выбран: **{chosen_student}**!", parse_mode='Markdown',
                                    reply_markup=get_main_keyboard())


# Обработка кнопки "❌ Удалить ученика"
async def remove_student_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    if not students_list:
        await update.message.reply_text("📝 Ваш список учеников пуст!", reply_markup=get_main_keyboard())
        return

    # Создаем клавиатуру с учениками для удаления
    keyboard = []
    for i, student in enumerate(students_list, 1):
        keyboard.append([KeyboardButton(f"❌ {i}. {student}")])

    keyboard.append([KeyboardButton("🔙 Назад")])

    remove_keyboard = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    list_text = "🗑️ Выберите ученика для удаления:\n\n"
    list_text += "\n".join([f"{i}. {name}" for i, name in enumerate(students_list, 1)])

    await update.message.reply_text(list_text, reply_markup=remove_keyboard)


# Обработка выбора ученика для удаления
async def process_remove_student(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    choice = update.message.text

    if choice == "🔙 Назад":
        await update.message.reply_text("✅ Возвращаемся в главное меню.", reply_markup=get_main_keyboard())
        return

    # Пытаемся извлечь номер из текста кнопки
    try:
        # Формат: "❌ 1. Имя Фамилия"
        if choice.startswith("❌ "):
            choice = choice[3:]  # Убираем "❌ "

        # Извлекаем номер (первое число до точки)
        index_str = choice.split('.')[0].strip()
        index = int(index_str) - 1

        if 0 <= index < len(students_list):
            removed_student = students_list.pop(index)
            save_user_students(user_id, students_list)
            await update.message.reply_text(
                f"✅ Ученик '{removed_student}' удален из вашего списка!\n📊 Осталось учеников: {len(students_list)}",
                reply_markup=get_main_keyboard()
            )
        else:
            await update.message.reply_text("❌ Неверный номер ученика!", reply_markup=get_main_keyboard())

    except (ValueError, IndexError):
        # Если не удалось распарсить номер, ищем по полному имени
        student_name = choice
        if student_name.startswith("❌ "):
            # Пытаемся извлечь имя после номера
            parts = student_name.split('.', 1)
            if len(parts) > 1:
                student_name = parts[1].strip()

        if student_name in students_list:
            students_list.remove(student_name)
            save_user_students(user_id, students_list)
            await update.message.reply_text(
                f"✅ Ученик '{student_name}' удален из вашего списка!\n📊 Осталось учеников: {len(students_list)}",
                reply_markup=get_main_keyboard()
            )
        else:
            await update.message.reply_text(f"❌ Ученик '{student_name}' не найден в вашем списке!",
                                            reply_markup=get_main_keyboard())


# Обработка кнопки "🗑️ Очистить список"
async def clear_list_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    if not students_list:
        await update.message.reply_text("📝 Ваш список учеников уже пуст!", reply_markup=get_main_keyboard())
        return

    # Создаем клавиатуру подтверждения
    keyboard = [
        [KeyboardButton("✅ Да, очистить список"), KeyboardButton("❌ Нет, отменить")]
    ]
    confirm_keyboard = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    await update.message.reply_text(
        f"⚠️ Вы уверены что хотите очистить весь список?\n📊 Будет удалено {len(students_list)} учеников!",
        reply_markup=confirm_keyboard
    )


# Обработка подтверждения очистки
async def process_clear_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)

    choice = update.message.text

    if choice == "✅ Да, очистить список":
        students_list.clear()
        save_user_students(user_id, students_list)
        await update.message.reply_text("🗑️ Ваш список учеников очищен!", reply_markup=get_main_keyboard())
    else:
        await update.message.reply_text("✅ Очистка отменена.", reply_markup=get_main_keyboard())


# Обработка кнопки "📊 Количество"
async def count_students_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    students_list = get_user_students(user_id)
    count = len(students_list)

    if count == 0:
        await update.message.reply_text("📝 Ваш список учеников пуст!", reply_markup=get_main_keyboard())
    else:
        await update.message.reply_text(f"📊 Количество учеников в вашем списке: {count}",
                                        reply_markup=get_main_keyboard())


# Обработка кнопки "ℹ️ Помощь"
async def help_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
🎛️ **Управление ботом через кнопки:**

📝 **Добавить ученика** - добавить нового ученика в список
📋 **Список учеников** - посмотреть всех учеников
🎲 **Выбрать случайного** - случайный выбор ученика
❌ **Удалить ученика** - удалить конкретного ученика
🗑️ **Очистить список** - полностью очистить список
📊 **Количество** - посчитать учеников в списке

💡 **Особенности:**
- У каждого пользователя свой список
- Данные сохраняются после перезапуска
- Список виден только вам
    """
    await update.message.reply_text(help_text, reply_markup=get_main_keyboard())


# Обработка обычных сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"🤖 {user.first_name}, используйте кнопки для управления ботом!",
        reply_markup=get_main_keyboard()
    )


# Обработка ошибок
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.error(f"Ошибка: {context.error}")
    if update and update.message:
        await update.message.reply_text("❌ Произошла ошибка. Попробуйте еще раз.", reply_markup=get_main_keyboard())


# Основная функция
def main():
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # ConversationHandler для добавления ученика
    conv_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📝 Добавить ученика$"), add_student_button)],
        states={
            ADD_STUDENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_student_name)],
        },
        fallbacks=[MessageHandler(filters.Regex("^🔙 Назад$"), cancel)],
    )

    # Добавляем обработчики
    application.add_handler(conv_handler)
    application.add_handler(CommandHandler("start", start))

    # Обработчики кнопок
    application.add_handler(MessageHandler(filters.Regex("^📋 Список учеников$"), show_list_button))
    application.add_handler(MessageHandler(filters.Regex("^🎲 Выбрать случайного$"), choose_student_button))
    application.add_handler(MessageHandler(filters.Regex("^❌ Удалить ученика$"), remove_student_button))
    application.add_handler(MessageHandler(filters.Regex("^🗑️ Очистить список$"), clear_list_button))
    application.add_handler(MessageHandler(filters.Regex("^📊 Количество$"), count_students_button))
    application.add_handler(MessageHandler(filters.Regex("^ℹ️ Помощь$"), help_button))

    # Обработчики специальных кнопок
    application.add_handler(MessageHandler(filters.Regex("^❌ \\d+\\. .+"), process_remove_student))
    application.add_handler(MessageHandler(filters.Regex("^✅ Да, очистить список$"), process_clear_confirmation))
    application.add_handler(MessageHandler(filters.Regex("^❌ Нет, отменить$"), process_clear_confirmation))
    application.add_handler(MessageHandler(filters.Regex("^🔙 Назад$"), start))

    # Обработчик обычных сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Обработчик ошибок
    application.add_error_handler(error_handler)

    # Запускаем бота
    print("Бот с кнопками запущен...")
    all_data = load_all_data()
    print(f"Загружено пользователей: {len(all_data)}")
    application.run_polling()


if __name__ == "__main__":
    main()
