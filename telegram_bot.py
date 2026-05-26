import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

from src.config import TELEGRAM_BOT_TOKEN
from src.rag_pipeline import generate_answer, reset_conversation, send_escalation
from src.vector_store import vector_store

# Хранилище контекстов диалогов для разных пользователей
user_sessions = {}

# Принудительная загрузка индекса при старте
print("🚀 Загрузка индекса FAISS...")
if not vector_store.load():
    print("⚠️ Индекс не найден, создаю новый...")
    vector_store.load_documents("data")
    vector_store.build_index()
    vector_store.save()
print(f"✅ Индекс загружен: {vector_store.index.ntotal if vector_store.index else 0} векторов")

def get_user_info(update: Update) -> dict:
    """Извлекает информацию о пользователе Telegram"""
    user = update.effective_user
    return {
        "name": user.first_name or "Пользователь",
        "username": user.username or f"id_{user.id}",
        "user_id": user.id,
        "source": "telegram",
        "department": user_sessions.get(user.id, {}).get("department", "не указано")
    }

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_info = get_user_info(update)
    user_id = user_info["user_id"]
    
    # Сброс состояния пользователя
    if user_id not in user_sessions:
        user_sessions[user_id] = {"history": [], "department": None, "last_question": "", "last_answer": "", "escalated": False}
    else:
        user_sessions[user_id]["escalated"] = False
        user_sessions[user_id]["history"] = []
        user_sessions[user_id]["last_question"] = ""
        user_sessions[user_id]["last_answer"] = ""
    
    # Кнопки для выбора подразделения
    keyboard = [
        [
            InlineKeyboardButton("🏭 Склад", callback_data="dept_Склад"),
            InlineKeyboardButton("🏪 Магазин", callback_data="dept_Магазин"),
            InlineKeyboardButton("🏢 Офис", callback_data="dept_Офис"),
            InlineKeyboardButton("🚗 Гараж", callback_data="dept_Гараж")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"🤖 Привет, {user_info['name']}! Я IT-ассистент компании «ТехноЛогист».\n\n"
        f"Задавай вопросы по:\n"
        f"• паролям и учётным записям\n"
        f"• кассам и принтерам чеков\n"
        f"• Wi-Fi и ТСД (терминалам)\n"
        f"• почте и VPN\n"
        f"• потере ноутбука и безопасности\n\n"
        f"👇 **Выбери своё подразделение:**",
        reply_markup=reply_markup
    )

async def department_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    department = query.data.replace("dept_", "")
    
    if user_id not in user_sessions:
        user_sessions[user_id] = {"history": [], "department": None, "last_question": "", "last_answer": "", "escalated": False}
    
    user_sessions[user_id]["department"] = department
    user_sessions[user_id]["escalated"] = False
    
    await query.edit_message_text(
        f"✅ Подразделение **{department}** установлено!\n\n"
        f"Теперь можешь задавать вопросы. Если инструкция не поможет — нажми ❌ Не помогло."
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для сброса диалога /reset"""
    user_id = update.effective_user.id
    reset_conversation(f"tg_{user_id}")
    
    if user_id in user_sessions:
        user_sessions[user_id]["history"] = []
        user_sessions[user_id]["last_question"] = ""
        user_sessions[user_id]["last_answer"] = ""
        user_sessions[user_id]["escalated"] = False
    
    await update.message.reply_text("🔄 Диалог сброшен. Можете начинать заново.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    # Проверка: если пользователь в состоянии эскалации — просим /start
    if user_sessions.get(user_id, {}).get("escalated", False):
        await update.message.reply_text(
            "⚠️ Предыдущий диалог завершён эскалацией.\n"
            "Напишите /start, чтобы начать новый диалог."
        )
        return
    
    user_text = update.message.text
    user_info = get_user_info(update)
    
    if user_id not in user_sessions:
        user_sessions[user_id] = {"history": [], "department": None, "last_question": "", "last_answer": "", "escalated": False}
    
    history = user_sessions[user_id]["history"]
    
    await update.message.reply_chat_action("typing")
    
    answer = generate_answer(user_text, user_info, history)
    
    # Сохраняем последний вопрос и ответ
    user_sessions[user_id]["last_question"] = user_text
    user_sessions[user_id]["last_answer"] = answer
    
    # Если ответ — эскалация (текст содержит "создал заявку"), не добавляем кнопки
    if "создал заявку" in answer.lower() or "не нашёл информации" in answer.lower():
        await update.message.reply_text(answer)
        # Если это эскалация, помечаем пользователя
        if "создал заявку" in answer.lower():
            user_sessions[user_id]["escalated"] = True
    else:
        # Кнопки под ответом
        keyboard = [
            [
                InlineKeyboardButton("✅ Помогло", callback_data=f"helpful_{user_id}"),
                InlineKeyboardButton("❌ Не помогло", callback_data=f"not_helpful_{user_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(answer, reply_markup=reply_markup)
    
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": answer})
    
    if len(history) > 10:
        user_sessions[user_id]["history"] = history[-10:]

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data.startswith("helpful"):
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("🙏 Спасибо за обратную связь! Рад, что смог помочь.")
    
    elif data.startswith("not_helpful"):
        # Удаляем кнопки
        await query.edit_message_reply_markup(reply_markup=None)
        
        last_question = user_sessions.get(user_id, {}).get("last_question", "неизвестно")
        last_answer = user_sessions.get(user_id, {}).get("last_answer", "неизвестно")
        
        user_info = get_user_info(update)
        
        send_escalation(
            user_info, 
            last_question,
            "Пользователь нажал кнопку «❌ Не помогло»", 
            f"💡 **Ответ ассистента:**\n{last_answer[:300]}"
        )
        
        # Отправляем финальное сообщение и помечаем пользователя
        await query.message.reply_text(
            "Понял. Создал заявку в IT-отдел. С вами свяжутся в ближайшее время.\n\n"
            "⚠️ Этот диалог завершён. Напишите /start, чтобы начать новый диалог."
        )
        
        # Сбрасываем сессию и помечаем эскалацию
        if user_id in user_sessions:
            user_sessions[user_id]["history"] = []
            user_sessions[user_id]["last_question"] = ""
            user_sessions[user_id]["last_answer"] = ""
            user_sessions[user_id]["escalated"] = True

def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CallbackQueryHandler(department_callback, pattern="dept_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_callback, pattern="helpful_|not_helpful_"))
    
    print("🚀 Telegram бот запущен...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()