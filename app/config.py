import os
from dotenv import load_dotenv

# Загружаем переменные окружения из .env до чтения настроек
load_dotenv()

# Значения по умолчанию позволяют запускать сервис без .env локально и в тестах
DB_PATH = os.getenv("DB_PATH", "app.db")
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
DOCS_DIR = os.getenv("DOCS_DIR", "./docs")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:1234/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio")
LLM_MODEL = os.getenv("LLM_MODEL", "local-model")
