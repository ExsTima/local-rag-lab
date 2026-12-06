from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3
import chromadb
from openai import OpenAI
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

load_dotenv()

class TaskIn(BaseModel):
    title: str
    done: bool = False

class AskIn(BaseModel):
  question: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db() 
    yield

 
app = FastAPI(lifespan=lifespan)
DB_PATH = os.getenv("DB_PATH", "app.db")

@app.get("/hello")
def say_hello():
    return {"message": "Привет от FastAPI!"}


@app.get("/info")
def get_info():
    return {"author": "ExsTima", "stack": ["Python", "SQL", "FastAPI"]}


@app.post("/tasks")
def create_task(task: TaskIn):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tasks (title, done) VALUES (?, ?)",
        (task.title, int(task.done)),
    )
    conn.commit()
    conn.close()
    return {"status": "saved", "title": task.title}


@app.get("/tasks")
def list_tasks():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, title, done FROM tasks ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return {"tasks": rows}

@app.get("/tasks/{task_id}")
def get_one_task(task_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, title, done FROM tasks WHERE id = ?", (task_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:                              
       raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"task": row}


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Задача не найдена")
    conn.close()
    return {"deleted": task_id}

@app.patch("/tasks/{task_id}")
def complete_task(task_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET done = 1 WHERE id = ?",(task_id,))
    conn.commit()
    if cur.rowcount == 0:
       conn.close()
       raise HTTPException(status_code=404, detail="Задача не найдена")
    else:
        conn.close()
        return {"completed": task_id}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS ask_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    sources TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
    """)
    conn.commit()
    conn.close()



def run_rag(question: str) -> tuple[str, list[str]]:
    chroma = chromadb.PersistentClient(path=os.getenv("CHROMA_PATH", "./chroma_db"))
    collection = chroma.get_or_create_collection(name="docs_kb")
    results = collection.query(query_texts=[question], n_results=3)
    chunks = results["documents"][0]
    if not chunks:
        return "В документах нет информации.", []
    sources = sorted({m["source"] for m in results["metadatas"][0]})
    context = "\n---\n".join(chunks)
    prompt = (
        "Ответь на вопрос, опираясь ТОЛЬКО на <context>. "
        "Если ответа нет, скажи: 'В документах нет информации'.\n\n"
        f"<context>\n{context}\n</context>\n\nВопрос: {question}"
    )
    llm = OpenAI(base_url=os.getenv("LLM_BASE_URL", "http://localhost:1234/v1"), api_key=os.getenv("LLM_API_KEY", "lm-studio"))
    resp = llm.chat.completions.create(
        model=os.getenv("LLM_MODEL", "local-model"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    return resp.choices[0].message.content, sources

@app.post("/ask")
def ask_docs(body: AskIn):
    answer, sources = run_rag(body.question)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO ask_logs (question, answer, sources) VALUES (?, ?, ?)",
        (body.question, answer, ", ".join(sources)),
    )
    conn.commit()
    conn.close()
    return {"question": body.question, "answer": answer, "sources": sources}

@app.get("/ask/logs")
def get_ask_logs():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, question, answer, sources, created_at FROM ask_logs ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return {"logs": rows}