import streamlit as st
from src.rag_pipeline import generate_answer, reset_conversation, send_escalation, check_escalation
from src.vector_store import vector_store

st.set_page_config(page_title="IT-ассистент ТехноЛогист", page_icon="🤖")

st.title("🤖 IT-ассистент")
st.markdown("Задайте вопрос по IT-поддержке (пароли, кассы, принтеры, Wi-Fi, ТСД, почта, VPN)")

# Инициализация сессии
if "messages" not in st.session_state:
    st.session_state.messages = []
if "user_info" not in st.session_state:
    st.session_state.user_info = None
if "last_question" not in st.session_state:
    st.session_state.last_question = ""
if "last_answer" not in st.session_state:
    st.session_state.last_answer = ""
if "escalated" not in st.session_state:
    st.session_state.escalated = False
if "feedback_sent" not in st.session_state:
    st.session_state.feedback_sent = False
if "need_rerun" not in st.session_state:
    st.session_state.need_rerun = False

# Обработка rerun после эскалации
if st.session_state.need_rerun:
    st.session_state.need_rerun = False
    st.rerun()

# Выбор подразделения
if st.session_state.user_info is None:
    st.sidebar.title("👤 Идентификация")
    department = st.sidebar.selectbox(
        "Выберите ваше подразделение:",
        ["Склад", "Магазин", "Офис", "Гараж", "Другое"]
    )
    name = st.sidebar.text_input("Ваше имя (опционально):")
    if st.sidebar.button("Начать работу"):
        st.session_state.user_info = {
            "name": name if name else "Сотрудник",
            "department": department,
            "source": "streamlit",
            "user_id": f"web_{department}_{name if name else 'user'}"
        }
        st.session_state.escalated = False
        st.session_state.feedback_sent = False
        st.rerun()
    st.stop()

# Проверка эскалации
if st.session_state.escalated:
    st.sidebar.warning("⚠️ Диалог завершён эскалацией. Нажмите кнопку ниже, чтобы начать новый диалог.")
    if st.sidebar.button("🔄 Начать новый диалог", key="reset_after_escalation"):
        user_key = st.session_state.user_info.get("user_id", "default")
        reset_conversation(user_key)
        st.session_state.messages = []
        st.session_state.user_info = None
        st.session_state.last_question = ""
        st.session_state.last_answer = ""
        st.session_state.escalated = False
        st.session_state.feedback_sent = False
        st.rerun()
    st.stop()

# Отображение информации
st.sidebar.markdown(f"**Вы вошли как:**")
st.sidebar.markdown(f"👤 {st.session_state.user_info['name']}")
st.sidebar.markdown(f"🏭 {st.session_state.user_info['department']}")

# Кнопка сброса
if st.sidebar.button("🔄 Начать новый диалог", key="reset_normal"):
    user_key = st.session_state.user_info.get("user_id", "default")
    reset_conversation(user_key)
    st.session_state.messages = []
    st.session_state.user_info = None
    st.session_state.last_question = ""
    st.session_state.last_answer = ""
    st.session_state.escalated = False
    st.session_state.feedback_sent = False
    st.rerun()

# Загрузка индекса
if "index_loaded" not in st.session_state:
    with st.spinner("Загрузка базы знаний..."):
        if not vector_store.load():
            vector_store.load_documents("data")
            vector_store.build_index()
            vector_store.save()
    st.session_state.index_loaded = True

# История чата
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ============================================================
# ФОРМА ДЛЯ ВВОДА ВОПРОСА
# ============================================================

with st.form(key="question_form", clear_on_submit=True):
    prompt = st.text_input("Введите ваш вопрос:", key="question_input", disabled=st.session_state.escalated)
    submitted = st.form_submit_button("Отправить")
    
    if submitted and prompt and not st.session_state.escalated:
        # Добавляем вопрос в историю
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.last_question = prompt
        st.session_state.feedback_sent = False
        
        # Генерируем ответ
        with st.spinner("Думаю..."):
            answer = generate_answer(prompt, st.session_state.user_info, st.session_state.messages[:-1])
            st.session_state.last_answer = answer
        
        st.session_state.messages.append({"role": "assistant", "content": answer})
        
        # Проверяем, не является ли ответ эскалацией
        if "создал заявку" in answer.lower() or "не нашёл информации" in answer.lower():
            st.session_state.escalated = True
            st.session_state.feedback_sent = True
        
        st.rerun()

# ============================================================
# КНОПКИ ОБРАТНОЙ СВЯЗИ (отдельно, вне формы)
# ============================================================

if not st.session_state.escalated and not st.session_state.feedback_sent and len(st.session_state.messages) > 0:
    last_msg = st.session_state.messages[-1]
    if last_msg["role"] == "assistant" and "создал заявку" not in last_msg["content"].lower():
        
        st.markdown("---")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Помогло", key="helpful_feedback"):
                st.session_state.feedback_sent = True
                st.success("🙏 Спасибо за обратную связь!")
                st.rerun()
        
        with col2:
            if st.button("❌ Не помогло", key="not_helpful_feedback"):
                st.session_state.feedback_sent = True
                
                # Отправляем эскалацию
                need_esc, reason = check_escalation("Не помогло")
                if need_esc:
                    send_escalation(
                        st.session_state.user_info,
                        st.session_state.last_question,
                        reason,
                        f"💡 **Ответ ассистента:**\n{st.session_state.last_answer[:300]}"
                    )
                
                st.session_state.escalated = True
                st.warning("✅ Создал заявку в IT-отдел. С вами свяжутся. Диалог завершён.")
                st.rerun()