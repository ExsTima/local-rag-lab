from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from openai import OpenAIError

from app import db, rag
from app.schemas import AskIn, TaskIn


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализирует таблицы БД при запуске FastAPI-приложения."""
    # Код до yield выполняется один раз при старте сервера (создаём таблицы БД)
    db.init_db()
    yield


app = FastAPI(
    title="Local RAG Lab",
    description="REST API сервис для управления задачами и локального RAG-поиска по документам.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["System"])
def health_check():
    """Проверяет, что сервис запущен и отвечает."""
    return {"status": "ok"}


@app.post("/tasks", status_code=201, tags=["Tasks"])
def create_task(task: TaskIn):
    """Создаёт новую задачу и возвращает её со статусом 201."""
    return db.create_task(task.title, task.done)


@app.get("/tasks", tags=["Tasks"])
def list_tasks(done: bool | None = None):
    """Возвращает список задач; query-параметр ?done=true/false фильтрует по статусу."""
    return {"tasks": db.list_tasks(done=done)}


@app.get("/tasks/{task_id}", tags=["Tasks"])
def get_task(task_id: int):
    """Возвращает задачу по id или ошибку 404, если её нет."""
    task = db.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


# PATCH (а не PUT), так как обновляем только статус done, а не всю задачу целиком
@app.patch("/tasks/{task_id}", tags=["Tasks"])
def complete_task(task_id: int):
    """Отмечает задачу выполненной (404, если id не найден)."""
    if not db.mark_task_done(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"completed": task_id}


@app.delete("/tasks/{task_id}", tags=["Tasks"])
def delete_task(task_id: int):
    """Удаляет задачу по id (404, если id не найден)."""
    if not db.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"deleted": task_id}


@app.post("/ask", tags=["RAG"])
def ask_docs(body: AskIn):
    """Отвечает на вопрос по документам через RAG и сохраняет результат в лог."""
    try:
        answer, sources = rag.run_rag(body.question)
    except OpenAIError as exc:
        # Отдаём 503 (внешний сервис недоступен) вместо 500, чтобы не падать как при баге сервера
        raise HTTPException(
            status_code=503,
            detail="LLM-сервер недоступен. Убедитесь, что LM Studio запущен.",
        ) from exc

    db.save_ask_log(body.question, answer, sources)
    return {"question": body.question, "answer": answer, "sources": sources}


@app.get("/ask/logs", tags=["RAG"])
def get_ask_logs():
    """Возвращает историю вопросов и ответов RAG."""
    return {"logs": db.list_ask_logs()}
