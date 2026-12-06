# Local RAG Lab

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg)](Dockerfile)
[![CI](https://github.com/ExsTima/local-rag-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/ExsTima/local-rag-lab/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Модульный REST API сервис на **FastAPI** для управления задачами (CRUD) и локального **RAG** (вопросно-ответного поиска по документам `.docx`, `.txt`, `.md`) на базе **ChromaDB**, **LM Studio** и **SQLite**.

## Возможности

- **Tasks CRUD (`/tasks`)** — создание, список, просмотр по ID, отметка выполнения и удаление задач с хранением в SQLite.
- **Local RAG (`/ask`, `/ask/logs`)** — поиск релевантных фрагментов документов в локальной векторной базе ChromaDB, генерация ответа через OpenAI-совместимый API (LM Studio), логирование истории запросов и корректная обработка недоступности LLM (`503 Service Unavailable`).
- **Индексация документов (`scripts/index_docs.py`)** — разбивка `.docx` / `.txt` / `.md` на чанки с перекрытием и инкрементальная загрузка в ChromaDB без дубликатов.
- **Инженерная база** — модульная структура, `lifespan` для автоинициализации таблиц БД, конфигурация через `.env`, автотесты (`pytest`) и контейнеризация (`Docker`).

## Стек

| Категория | Технологии |
|---|---|
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic |
| Хранение | SQLite (`sqlite3`), ChromaDB |
| LLM / Документы | OpenAI Python SDK (LM Studio), `python-docx` |
| Тестирование | `pytest`, `httpx` (`TestClient`, `tmp_path`, `monkeypatch`) |
| Инфраструктура | `uv`, `python-dotenv`, Docker |

## Структура проекта

```text
local-rag-lab/
├── app/
│   ├── __init__.py
│   ├── config.py        # Загрузка .env и настройки сервиса
│   ├── schemas.py       # Pydantic-модели входных данных
│   ├── db.py            # SQLite: схема таблиц и запросы (tasks, ask_logs)
│   ├── rag.py           # Чанкинг, индексация ChromaDB и RAG-пайплайн
│   └── main.py          # FastAPI-приложение, lifespan и роуты
├── scripts/
│   └── index_docs.py    # CLI-скрипт индексации документов из docs/
├── tests/
│   └── test_api.py      # Интеграционные и unit-тесты
├── .github/workflows/
│   └── ci.yml           # GitHub Actions: автозапуск pytest
├── Dockerfile
├── .dockerignore
├── .env.example
├── LICENSE
├── pyproject.toml
└── uv.lock
```

## Эндпоинты API

| Метод | Путь | Описание |
|---|---|---|
| `GET` | `/health` | Проверка состояния сервиса |
| `POST` | `/tasks` | Создать задачу (`201 Created`) |
| `GET` | `/tasks` | Получить список всех задач |
| `GET` | `/tasks/{task_id}` | Получить задачу по ID (`404`, если не найдена) |
| `PATCH` | `/tasks/{task_id}` | Отметить задачу выполненной |
| `DELETE` | `/tasks/{task_id}` | Удалить задачу |
| `POST` | `/ask` | Задать вопрос по проиндексированным документам (`503`, если LLM недоступна) |
| `GET` | `/ask/logs` | История вопросов, ответов и источников |

## Быстрый старт (локально)

1. Установите зависимости:
   ```powershell
   uv sync
   ```
2. Создайте файл `.env` на основе шаблона:
   ```powershell
   Copy-Item .env.example .env
   ```
3. *(Опционально для RAG)* Положите `.docx` / `.txt` / `.md` файлы в папку `docs/`, проиндексируйте их и запустите локальный сервер **LM Studio**:
   ```powershell
   uv run python -m scripts.index_docs
   ```
4. Запустите API-сервер:
   ```powershell
   uv run uvicorn app.main:app --reload
   ```
5. Откройте интерактивную документацию Swagger UI: `http://127.0.0.1:8000/docs`

## Запуск в Docker

```powershell
docker build -t local-rag-lab .
docker run --rm -p 8000:8000 local-rag-lab
```

После запуска сервис и Swagger UI доступны по адресу `http://127.0.0.1:8000/docs`.

## Тестирование

Тесты используют изолированную временную БД (`tmp_path`) и подменяют вызов LLM (`monkeypatch`), поэтому запускаются быстро и без запущенной LM Studio:

```powershell
uv run pytest -v
```
