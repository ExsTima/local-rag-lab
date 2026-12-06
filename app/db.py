from contextlib import closing
import sqlite3

from app import config


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(_connect()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                done INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ask_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                sources TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def create_task(title: str, done: bool = False) -> dict:
    with closing(_connect()) as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, done) VALUES (?, ?)",
            (title, int(done)),
        )
        conn.commit()
        return {"id": cur.lastrowid, "title": title, "done": done}


def list_tasks() -> list[dict]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT id, title, done FROM tasks ORDER BY id DESC"
        ).fetchall()
        return [
            {"id": r["id"], "title": r["title"], "done": bool(r["done"])}
            for r in rows
        ]


def get_task(task_id: int) -> dict | None:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT id, title, done FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        if row is None:
            return None
        return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


def mark_task_done(task_id: int) -> bool:
    with closing(_connect()) as conn:
        cur = conn.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
        conn.commit()
        return cur.rowcount > 0


def delete_task(task_id: int) -> bool:
    with closing(_connect()) as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cur.rowcount > 0


def save_ask_log(question: str, answer: str, sources: list[str]) -> None:
    with closing(_connect()) as conn:
        conn.execute(
            "INSERT INTO ask_logs (question, answer, sources) VALUES (?, ?, ?)",
            (question, answer, ", ".join(sources)),
        )
        conn.commit()


def list_ask_logs() -> list[dict]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT id, question, answer, sources, created_at "
            "FROM ask_logs ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
