# 🤖 IT-ассистент «ТехноЛогист»

Корпоративный ИИ-ассистент для IT-поддержки сотрудников. Отвечает на вопросы, ищет инструкции в базе знаний, эскалирует проблему в IT-отдел, если инструкция не помогла.

## 🎯 Возможности

- ✅ Ответы на вопросы по IT (пароли, кассы, принтеры, Wi-Fi, ТСД, VPN, почта)
- ✅ Поиск по ключевым словам + векторный поиск (FAISS + эмбеддинги)
- ✅ Генерация ответов через YandexGPT Lite
- ✅ Эскалация в Telegram-канал IT-отдела при фразе «Не помогло» или по кнопке
- ✅ Обработка агрессии и срочных ситуаций (немедленная эскалация)
- ✅ Два интерфейса: Telegram бот и Streamlit веб-чат
- ✅ Поддержка диалога (история сообщений)
- ✅ Кнопки «Помогло» / «Не помогло» в обоих интерфейсах
- ✅ Сброс диалога и авторизации
- ✅ Docker-контейнеризация (запуск одной командой)

## 📁 Структура проекта
tech_support_rag-logist/
├── app.py # Streamlit веб-чат
├── telegram_bot.py # Telegram бот
├── requirements.txt # Зависимости Python
├── Dockerfile # Для сборки образа
├── docker-compose.yml # Оркестрация контейнеров
├── .env # Переменные окружения (ключи)
├── prompts/
│ └── system_prompt.md # Системный промпт ассистента
├── data/ # База знаний (20+ файлов .txt)
│ ├── customer/ # Вопросы покупателей
│ ├── no_it/ # Не IT-темы (HR, отпуск)
│ ├── printer/ # Принтеры чеков/этикеток
│ ├── store/ # Склад, ТСД
│ ├── pos/ # Кассовое оборудование
│ ├── security/ # Безопасность, эскалация
│ ├── it_common/ # Общие IT-вопросы
│ └── instructions/ # Инструкции (пароль, VPN, Wi-Fi, почта)
├── src/
│ ├── config.py # Конфигурация из .env
│ ├── embedder.py # Эмбеддинги (sentence-transformers)
│ ├── vector_store.py # FAISS + загрузка документов
│ ├── rag_pipeline.py # Основной пайплайн RAG + эскалация
│ └── utils.py # Вспомогательные функции
└── index_data/ # Автоматически: FAISS индекс + чанки


## 🚀 Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone <ваш-репозиторий>
cd tech_support_rag-logist

### 2. Настроить переменные окружения
Создайте файл .env в корне проекта:

YANDEX_FOLDER_ID=b1gc4kpi48n3s74k9fg7
YANDEX_API_KEY=ваш_секретный_ключ
TELEGRAM_BOT_TOKEN=ваш_токен_бота
IT_CHAT_ID=-1003921483222

Где взять:

YANDEX_FOLDER_ID — в консоли Yandex Cloud → каталог

YANDEX_API_KEY — сервисный аккаунт → API-ключи

TELEGRAM_BOT_TOKEN — @BotFather в Telegram

IT_CHAT_ID — ID канала/группы IT-отдела (отрицательное число)

### 3. Запустить через Docker

docker-compose up -d --build

Первый запуск займёт 5-8 минут (загрузка модели эмбеддингов ~1.5 ГБ).

### 4. Проверить работу
Streamlit: http://localhost:8501

Telegram бот: напишите /start

## 📝 Как пользоваться

### Через Streamlit (веб-чат)
Откройте http://localhost:8501

Выберите подразделение и имя

Введите вопрос в текстовое поле → нажмите «Отправить»

Под ответом появятся кнопки «✅ Помогло» и «❌ Не помогло»

Если инструкция помогла — нажмите «✅ Помогло»

Если не помогла — нажмите «❌ Не помогло» → отправится эскалация в IT-канал

После эскалации диалог завершается. Нажмите «Начать новый диалог» в боковой панели

### Через Telegram
Напишите боту /start

Выберите подразделение кнопками

Задайте вопрос

Под ответом появятся кнопки «✅ Помогло» и «❌ Не помогло»

Если инструкция не помогла — нажмите «❌ Не помогло»

Эскалация уйдёт в IT-канал, диалог завершится

Для нового диалога напишите /start

## 🧪 Примеры вопросов
Вопрос	Ожидаемый источник
«Как восстановить пароль?»	faq.txt / instructions_password.txt
«Не печатает принтер, что делать?»	printer_jam.txt / troubleshooting.txt
«Касса зависла»	pos_crash.txt
«Как настроить VPN на Windows?»	instructions_vpn.txt
«ТСД не подключается к Wi-Fi»	tsd_wifi.txt
«Что делать, если потерял ноутбук?»	security_laptop.txt
«Сколько у меня отпуска?»	Отказ, перенаправление в HR
«Не помогло» (после ответа)	Эскалация в IT-канал

## 🔧 Команды Telegram бота

Команда	Действие
/start	Начать диалог, выбрать подразделение
/reset	Сбросить историю диалога

## 📊 Архитектура

flowchart LR
    User[Пользователь] --> Interface[Интерфейс\nTelegram / Streamlit]
    Interface --> RAG[RAG Pipeline]
    RAG --> Keyword[Поиск по ключевым словам]
    RAG --> Vector[Векторный поиск FAISS]
    Keyword --> Prompt[Формирование промпта]
    Vector --> Prompt
    Prompt --> Yandex[YandexGPT Lite]
    Yandex --> Answer[Ответ пользователю]
    Answer -.-> |"Нажата кнопка ❌"| Escalation[Эскалация в IT-канал]

## 🔧 Управление

### Просмотр логов

docker-compose logs -f
docker-compose logs streamlit
docker-compose logs telegram-bot

### Перезапуск

docker-compose restart

### Остановка

docker-compose down

### Полная пересборка (очистка кэша)

docker-compose down
docker builder prune -f
docker-compose build --no-cache
docker-compose up -d

## 📦 Зависимости

Компонент	Технология
LLM	YandexGPT Lite (API)
Эмбеддинги	sentence-transformers (multilingual-e5-small)
Векторная БД	FAISS (CPU)
Веб-интерфейс	Streamlit
Telegram бот	python-telegram-bot
Контейнеризация	Docker + docker-compose

## 🛠️ Для разработки

### Локальный запуск (без Docker)

pip install -r requirements.txt
streamlit run app.py
# В другом терминале:
python telegram_bot.py

### Добавление новых документов
Поместите .txt файл в нужную папку в data/

Удалите старые индексы: rm -rf index_data/*

Перезапустите контейнеры

## 📄 Лицензия
Учебный проект. Используются только тестовые/вымышленные данные.

## 🙏 Благодарности
Yandex Cloud за API

Streamlit за быстрый UI

FAISS за векторный поиск

sentence-transformers за эмбеддинги

## 📬 Контакты
По вопросам доработки и интеграции: [ email]

Дата создания: май 2026
Версия: 1.0.0
