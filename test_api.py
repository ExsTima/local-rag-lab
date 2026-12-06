from fastapi.testclient import TestClient
from api import app
import pytest
import api

client = TestClient(app)



def test_hello():
  res = client.get("/hello")
  assert res.status_code == 200
  assert res.json()["message"] == "Привет от FastAPI!"

def test_info():
   res = client.get("/info")
   assert res.status_code == 200
   assert res.json()["author"] == "ExsTima"

def test_create_and_list_tasks():
  res = client.post("/tasks", json={"title": "Купить молоко"})
  assert res.status_code == 200
  assert res.json()["title"] == "Купить молоко"
  res = client.get("/tasks")
  assert res.status_code == 200
  assert len(res.json()["tasks"]) == 1

def test_complete_and_delete_task():
   res = client.post("/tasks", json={"title": "Купить молоко"})
   assert res.status_code == 200
   res = client.patch("/tasks/1")
   assert res.status_code == 200
   res = client.delete("/tasks/1")
   assert res.status_code == 200
   res = client.get("/tasks")
   assert len(res.json()["tasks"]) == 0

def test_task_not_found():
   res = client.get("/tasks/999")
   assert res.status_code == 404


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    db_file = str(tmp_path / "test.db")
    monkeypatch.setattr(api, "DB_PATH", db_file)
    api.init_db()

def test_ask(monkeypatch):
    def fake_rag(question: str):
        return "Тестовый ответ", ["doc1.txt"]

    monkeypatch.setattr(api, "run_rag", fake_rag)
    res = client.post("/ask", json={"question": "Что в документе?"})
    assert res.status_code == 200
    assert res.json()["answer"] == "Тестовый ответ"
    assert res.json()["sources"] == ["doc1.txt"]

def test_ask_logs(monkeypatch):
    def fake_rag(question: str):
        return "Тестовый ответ", ["doc1.txt"]
     
    monkeypatch.setattr(api, "run_rag", fake_rag)
    client.post("/ask", json={"question": "Что в документе?"})
    res = client.get("/ask/logs")
    assert res.status_code == 200
    assert len(res.json()["logs"]) == 1
    assert res.json()["logs"][0][1] == "Что в документе?"


