from fastapi.testclient import TestClient
from openai import APIConnectionError
import pytest

from app import config, db, rag
from app.main import app

client = TestClient(app)


# autouse=True запускает фикстуру перед каждым тестом: изолирует БД во временной папке
@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Создаёт чистую временную БД перед каждым тестом, не трогая app.db."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()


def test_health():
    """Проверяет доступность эндпоинта /health."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_and_list_tasks():
    """Проверяет создание задачи (201) и её появление в общем списке."""
    res = client.post("/tasks", json={"title": "Купить молоко"})
    assert res.status_code == 201
    created = res.json()
    assert created["title"] == "Купить молоко"
    assert created["done"] is False

    res = client.get("/tasks")
    assert res.status_code == 200
    assert len(res.json()["tasks"]) == 1
    assert res.json()["tasks"][0]["title"] == "Купить молоко"


def test_get_complete_and_delete_task():
    """Проверяет полный жизненный цикл задачи: чтение, завершение (PATCH) и удаление."""
    task_id = client.post("/tasks", json={"title": "Сдать лабу"}).json()["id"]

    res = client.get(f"/tasks/{task_id}")
    assert res.status_code == 200
    assert res.json()["done"] is False

    res = client.patch(f"/tasks/{task_id}")
    assert res.status_code == 200
    assert client.get(f"/tasks/{task_id}").json()["done"] is True

    res = client.delete(f"/tasks/{task_id}")
    assert res.status_code == 200
    assert client.get("/tasks").json()["tasks"] == []


def test_task_not_found():
    """Проверяет возврат 404 при обращении к несуществующей задаче."""
    assert client.get("/tasks/999").status_code == 404
    assert client.patch("/tasks/999").status_code == 404
    assert client.delete("/tasks/999").status_code == 404


def test_ask_and_logs(monkeypatch):
    """Проверяет /ask с замоканным RAG и сохранение запроса в /ask/logs."""
    def fake_rag(question: str):
        return "Тестовый ответ", ["doc1.txt"]

    # Мокаем rag.run_rag, чтобы тесты работали в CI без запущенного LM Studio и ChromaDB
    monkeypatch.setattr(rag, "run_rag", fake_rag)

    res = client.post("/ask", json={"question": "Что в документе?"})
    assert res.status_code == 200
    assert res.json()["answer"] == "Тестовый ответ"
    assert res.json()["sources"] == ["doc1.txt"]

    logs_res = client.get("/ask/logs")
    assert logs_res.status_code == 200
    logs = logs_res.json()["logs"]
    assert len(logs) == 1
    assert logs[0]["question"] == "Что в документе?"
    assert logs[0]["answer"] == "Тестовый ответ"
    assert logs[0]["sources"] == "doc1.txt"


def test_ask_llm_unavailable(monkeypatch):
    """Проверяет ответ 503 и отсутствие записи в логах при недоступной LLM."""
    def broken_rag(question: str):
        raise APIConnectionError(request=None)

    monkeypatch.setattr(rag, "run_rag", broken_rag)

    res = client.post("/ask", json={"question": "Проверка ошибки"})
    assert res.status_code == 503
    assert client.get("/ask/logs").json()["logs"] == []


def test_chunk_text():
    """Проверяет нарезку текста с перекрытием и защиту от бесконечного цикла (ValueError)."""
    chunks = rag.chunk_text("abcdefghij", chunk_size=4, overlap=1)
    assert chunks == ["abcd", "defg", "ghij", "j"]

    with pytest.raises(ValueError):
        rag.chunk_text("hello", chunk_size=4, overlap=4)


def test_validation_error():
    """Проверяет ответ 422 при передаче пустых обязательных полей."""
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    assert client.post("/ask", json={"question": ""}).status_code == 422

def test_filter_tasks_by_done():
    """Проверяет фильтрацию задач по query-параметру ?done=true и ?done=false."""
    assert client.post("/tasks", json={"title": "A", "done": False}).status_code == 201
    assert client.post("/tasks", json={"title": "B", "done": True}).status_code == 201
    res_true = client.get("/tasks?done=true")
    tasks_true = res_true.json()["tasks"]
    assert res_true.status_code == 200
    assert len(tasks_true) == 1
    assert tasks_true[0]["title"] == "B"
    res_false = client.get("/tasks?done=false")
    tasks_false = res_false.json()["tasks"]
    assert res_false.status_code == 200
    assert len(tasks_false) == 1
    assert tasks_false[0]["title"] == "A"