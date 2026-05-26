import re
from typing import List, Dict, Any

def clean_text(text: str) -> str:
    """Очистка текста от лишних пробелов и спецсимволов"""
    # Удаляем множественные пробелы
    text = re.sub(r'\s+', ' ', text)
    # Удаляем пробелы в начале и конце
    text = text.strip()
    return text

def extract_keywords(text: str) -> List[str]:
    """Извлекает ключевые слова из текста (простейшая версия)"""
    # Убираем знаки препинания
    text = re.sub(r'[^\w\s]', ' ', text.lower())
    # Разбиваем на слова
    words = text.split()
    # Убираем стоп-слова (короткие и служебные)
    stop_words = {'это', 'или', 'для', 'без', 'если', 'то', 'что', 'как', 'и', 'в', 'на', 'с', 'к', 'у', 'о', 'по', 'из', 'за', 'над', 'под', 'про'}
    keywords = [w for w in words if len(w) > 3 and w not in stop_words]
    return keywords[:10]  # возвращаем первые 10 ключевых слов

def truncate_text(text: str, max_length: int = 500) -> str:
    """Обрезает текст до максимальной длины, добавляя ... в конце"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."