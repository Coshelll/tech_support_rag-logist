import re
import requests
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from src.config import YANDEX_API_KEY, YANDEX_FOLDER_ID, YANDEX_GPT_MODEL, TOP_K_RESULTS, IT_CHAT_ID
from src.vector_store import vector_store

# ============================================================
# КОНФИГУРАЦИЯ
# ============================================================

KEYWORD_MAP = {
    "пароль": ["пароль", "сбросить пароль", "сменить пароль", "забыл пароль", "восстановить пароль"],
    "почта": ["почта", "email", "outlook", "настроить почту"],
    "vpn": ["vpn", "подключиться", "удалёнка", "удаленный доступ"],
    "принтер": ["принтер", "печатает", "бумага", "зажевал", "картридж", "тонер"],
    "касса": ["касса", "pos", "терминал", "чек", "зависла", "ошибка", "экран"],
    "tsd": ["тсд", "терминал сбора", "сканер", "штрихкод"],
    "ноутбук": ["ноутбук", "потерял", "украли", "ноут"],
}

URGENT_KEYWORDS = ["потерял ноутбук", "украли", "сгорел", "дым", "пожар", "авария", "срочно"]
ESCALATION_PHRASES = ["не помогло", "не помог", "не работает", "не сработало", "не получилось", "не помогает"]

# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def load_system_prompt() -> str:
    prompt_path = Path(__file__).parent.parent / "prompts" / "system_prompt.md"
    if prompt_path.exists():
        with open(prompt_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "Ты — IT-ассистент компании «ТехноЛогист». Отвечай на русском, кратко, по делу."

def get_bot_token() -> str:
    from src.config import TELEGRAM_BOT_TOKEN
    return TELEGRAM_BOT_TOKEN

def send_telegram_message(chat_id: str, text: str) -> bool:
    token = get_bot_token()
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        response = requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}, timeout=10)
        return response.status_code == 200
    except Exception:
        return False

def send_escalation(user_info: dict, user_question: str, reason: str, context: str = ""):
    if not IT_CHAT_ID:
        return False
    user_name = user_info.get("name", "Пользователь")
    user_department = user_info.get("department", "не указано")
    user_source = user_info.get("source", "unknown")
    if user_source == "telegram":
        user_line = f"TG: @{user_info.get('username', 'unknown')}"
    else:
        user_line = f"Подразделение: {user_department}"
    urgency = "🚨 **СРОЧНО** 🚨\n" if any(kw in reason.lower() for kw in ["срочн", "авария", "пожар", "дым"]) else ""
    message = f"""{urgency}🚨 **ЭСКАЛАЦИЯ** 🚨

👤 **Пользователь:** {user_name}
📍 {user_line}
📋 **Вопрос пользователя:** {user_question}
❗️ **Причина:** {reason}
{context}
🕐 **Время:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Требуется внимание IT-отдела.
"""
    return send_telegram_message(IT_CHAT_ID, message)

def check_escalation(query: str) -> Tuple[bool, str]:
    query_lower = query.lower()
    for keyword in URGENT_KEYWORDS:
        if keyword in query_lower:
            return True, f"Срочная ситуация: {keyword}"
    if query.isupper() and len(query) > 10:
        return True, "Пользователь пишет КАПСЛОКОМ"
    for phrase in ESCALATION_PHRASES:
        if phrase in query_lower:
            return True, f"Пользователь сообщил: '{phrase}'"
    return False, ""

# ============================================================
# ПОИСК
# ============================================================

def keyword_search(query: str) -> List[Tuple[str, dict, float]]:
    query_lower = query.lower()
    results = []
    for idx, (text, metadata) in enumerate(vector_store.chunks):
        score = 0
        for topic, keywords in KEYWORD_MAP.items():
            for kw in keywords:
                if kw in query_lower and kw in text.lower():
                    score += 1
        if score > 0:
            results.append((text, metadata, min(score / 3, 1.0)))
    results.sort(key=lambda x: x[2], reverse=True)
    return results[:TOP_K_RESULTS]

def hybrid_search(query: str, top_k: int = TOP_K_RESULTS) -> List[Tuple[str, dict, float]]:
    keyword_results = keyword_search(query)
    vector_results = []
    if vector_store.index is not None:
        try:
            vector_results = vector_store.search(query, top_k=top_k)
        except Exception:
            pass
    seen = set()
    final = []
    for text, meta, score in keyword_results:
        if text not in seen:
            seen.add(text)
            final.append((text, meta, score))
    for text, meta, score in vector_results:
        if text not in seen:
            seen.add(text)
            final.append((text, meta, score))
    return final[:top_k]

# ============================================================
# YANDEX GPT
# ============================================================

def call_yandex_gpt(prompt: str) -> str:
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {
        "Authorization": f"Api-Key {YANDEX_API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/{YANDEX_GPT_MODEL}",
        "completionOptions": {"temperature": 0.2, "maxTokens": 1000},
        "messages": [
            {"role": "system", "text": load_system_prompt()},
            {"role": "user", "text": prompt}
        ]
    }
    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data["result"]["alternatives"][0]["message"]["text"]
    except Exception as e:
        print(f"Ошибка YandexGPT: {e}")
        return "Извините, произошла ошибка при вызове ИИ."

# ============================================================
# ГЛАВНАЯ ФУНКЦИЯ
# ============================================================

last_answer_cache = {}

def get_user_key(user_info: dict) -> str:
    if not user_info:
        return "default"
    if user_info.get("source") == "telegram":
        return f"tg_{user_info.get('user_id', 'unknown')}"
    return f"web_{user_info.get('department', 'unknown')}_{user_info.get('name', 'user')}"

def generate_answer(query: str, user_info: dict = None, history: List[dict] = None) -> str:
    user_key = get_user_key(user_info)
    need_esc, reason = check_escalation(query)
    if need_esc and user_info:
        last_answer = last_answer_cache.get(user_key, "")
        send_escalation(user_info, query, reason, f"💡 **Последний ответ ассистента:**\n{last_answer[:300]}")
        if user_key in last_answer_cache:
            del last_answer_cache[user_key]
        return "Понял. Создал заявку в IT-отдел. С вами свяжутся в ближайшее время."
    dialog_context = ""
    if history:
        dialog_context = "История диалога:\n"
        for msg in history[-5:]:
            role = "Пользователь" if msg["role"] == "user" else "Ассистент"
            dialog_context += f"{role}: {msg['content'][:200]}\n"
        dialog_context += "\n"
    search_results = hybrid_search(query)
    if not search_results:
        if user_info:
            send_escalation(user_info, query, "Нет информации в базе знаний", "")
        return "Не нашёл информации. Создал заявку в IT-отдел. С вами свяжутся."
    context_parts = [f"[Источник: {meta.get('source', 'unknown')}]\n{text}" for text, meta, _ in search_results]
    context = "\n\n---\n\n".join(context_parts)
    prompt = f"""{dialog_context}
Контекст:
{context}

Вопрос пользователя: {query}

Ответь кратко, по шагам, укажи источник. Не добавляй лишних фраз типа "✅ Помогло".
"""
    answer = call_yandex_gpt(prompt)
    answer = answer.replace("✅ Помогло", "").replace("❌ Не помогло", "").strip()
    last_answer_cache[user_key] = answer
    return answer

def reset_conversation(user_key: str):
    if user_key in last_answer_cache:
        del last_answer_cache[user_key]