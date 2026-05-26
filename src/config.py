import os
from dotenv import load_dotenv

load_dotenv()

# ---------- YandexGPT ----------
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
YANDEX_GPT_MODEL = "yandexgpt-lite"

# ---------- RAG ----------
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 150
TOP_K_RESULTS = 5
SIMILARITY_THRESHOLD = 0.6

# ---------- Vector Store ----------
FAISS_INDEX_PATH = "index_data/faiss_index.bin"
CHUNKS_PATH = "index_data/chunks.pkl"

# ---------- Embedder ----------
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
EMBEDDING_DEVICE = "cpu"

# ---------- Telegram ----------
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
IT_CHAT_ID = os.getenv("IT_CHAT_ID")  # ID канала/группы IT-отдела