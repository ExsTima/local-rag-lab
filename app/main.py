from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from openai import OpenAIError

from app import db, rag
from app.schemas import AskIn, TaskIn


@asynccontextmanager
async def lifespan(app: FastAPI):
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
    return {"status": "ok"}


@app.post("/tasks", status_code=201, tags=["Tasks"])
def create_task(task: TaskIn):
    return db.create_task(task.title, task.done)


@app.get("/tasks", tags=["Tasks"])
def list_tasks():
    return {"tasks": db.list_tasks()}


@app.get("/tasks/{task_id}", tags=["Tasks"])
def get_task(task_id: int):
    task = db.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


@app.patch("/tasks/{task_id}", tags=["Tasks"])
def complete_task(task_id: int):
    if not db.mark_task_done(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"completed": task_id}


@app.delete("/tasks/{task_id}", tags=["Tasks"])
def delete_task(task_id: int):
    if not db.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"deleted": task_id}


@app.post("/ask", tags=["RAG"])
def ask_docs(body: AskIn):
    try:
        answer, sources = rag.run_rag(body.question)
    except OpenAIError as exc:
        raise HTTPException(
            status_code=503,
            detail="LLM-сервер недоступен. Убедитесь, что LM Studio запущен.",
        ) from exc

    db.save_ask_log(body.question, answer, sources)
    return {"question": body.question, "answer": answer, "sources": sources}


@app.get("/ask/logs", tags=["RAG"])
def get_ask_logs():
    return {"logs": db.list_ask_logs()}
