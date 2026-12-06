# Local RAG Lab

Учебный и портфолио-сервис на **FastAPI**: REST API для управления задачами (CRUD) и локальный **RAG** (вопросно-ответный поиск по документам) на базе **ChromaDB**, **LM Studio** и **SQLite**.

## Стек

- **Python 3.10+** / **FastAPI** / **Uvicorn** / **Pydantic**
- **SQLite** — хранение задач и истории RAG-запросов (`ask_logs`)
- **ChromaDB** — локальное векторное хранилище фрагментов документов
- **OpenAI SDK** — подключение к локальной LLM через LM Studio (`http://localhost:1234/v1`)
- **pytest** + **httpx** — интеграционные тесты (`TestClient`, `tmp_path`, `monkeypatch`)
- **uv** — управление зависимостями и виртуальным окружением
- **Docker** — контейнеризация сервиса

## Структура проекта

```text
local-rag-lab/
├── api.py            # FastAPI-приложение, lifespan, CRUD и RAG-эндпоинты
├── rag_docs.py       # Скрипт индексации документов в ChromaDB
├── test_api.py       # Интеграционные тесты (7 тестов)
├── Dockerfile        # Сборка контейнера (python:3.10-slim + uv)
├── .dockerignore
├── .env.example      # Шаблон переменных окружения
├── pyproject.toml
└── uv.lock
```

## Эндпоинты

### Задачи (`/tasks`)
- `POST /tasks` — создать задачу
- `GET /tasks` — список всех задач
- `GET /tasks/{task_id}` — получить задачу по ID (`404`, если не найдена)
- `PATCH /tasks/{task_id}` — отметить задачу выполненной
- `DELETE /tasks/{task_id}` — удалить задачу

### RAG (`/ask`)
- `POST /ask` — найти релевантные фрагменты в ChromaDB, получить ответ от локальной LLM и сохранить запрос в `ask_logs`
- `GET /ask/logs` — история вопросов, ответов и источников

### Служебные
- `GET /hello`, `GET /info` — базовые check-эндпоинты

## Быстрый старт (локально)

1. Установите зависимости:
   ```powershell
   uv sync
   ```
2. Создайте файл `.env` на основе `.env.example`:
   ```powershell
   Copy-Item .env.example .env
   ```
3. Запустите сервер:
   ```powershell
   uv run uvicorn api:app --reload
   ```
4. Откройте Swagger UI: `http://127.0.0.1:8000/docs`

> Для работы `POST /ask` запустите локальный сервер в **LM Studio** (по умолчанию `http://localhost:1234/v1`) и предварительно проиндексируйте документы скриптом `rag_docs.py`.

## Запуск в Docker

```powershell
docker build -t local-rag-lab .
docker run --rm -p 8000:8000 local-rag-lab
```

После запуска документация доступна по адресу `http://127.0.0.1:8000/docs`.

## Тесты

Тесты изолированы от рабочей базы (`tmp_path`) и подменяют вызов LLM (`monkeypatch`), поэтому запускаются без LM Studio:

```powershell
uv run pytest -v
```
