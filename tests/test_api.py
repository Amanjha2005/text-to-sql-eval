import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    root = tmp_path / "database"
    (root / "demo").mkdir(parents=True)
    con = sqlite3.connect(root / "demo" / "demo.sqlite")
    con.execute("CREATE TABLE people (id INTEGER, name TEXT)")
    con.executemany("INSERT INTO people VALUES (?, ?)", [(1, "a"), (2, "b"), (3, "c")])
    con.commit()
    con.close()
    (root / "empty_folder").mkdir()
    monkeypatch.setattr(main, "DB_ROOT", root)
    monkeypatch.setattr(main, "predict", lambda q, db: ("SELECT * FROM people", 0))
    return TestClient(main.app)


def test_lists_only_real_databases(client):
    assert client.get("/api/databases").json() == {"databases": ["demo"]}


def test_runs_query_and_returns_columns(client):
    r = client.post("/api/query", json={"db_id": "demo", "question": "list people"})
    d = r.json()
    assert r.status_code == 200
    assert d["columns"] == ["id", "name"]
    assert len(d["rows"]) == 3
    assert d["error"] is None


def test_blocks_unsafe_sql(client, monkeypatch):
    monkeypatch.setattr(main, "predict", lambda q, db: ("DROP TABLE people", 0))
    d = client.post("/api/query", json={"db_id": "demo", "question": "remove everyone"}).json()
    assert "Blocked" in d["error"]
    assert d["rows"] == []


def test_sql_error_is_reported(client, monkeypatch):
    monkeypatch.setattr(main, "predict", lambda q, db: ("SELECT nope FROM people", 1))
    d = client.post("/api/query", json={"db_id": "demo", "question": "bad column"}).json()
    assert d["error"].startswith("SQL error")
    assert d["retries"] == 1


@pytest.mark.parametrize("db_id", ["missing", "../demo", "demo/../demo", "..\\demo"])
def test_unknown_or_tricky_database_is_rejected(client, db_id):
    r = client.post("/api/query", json={"db_id": db_id, "question": "list people"})
    assert r.status_code == 404


def test_model_failure_gives_502(client, monkeypatch):
    def boom(q, db):
        raise ConnectionError("ollama down")
    monkeypatch.setattr(main, "predict", boom)
    r = client.post("/api/query", json={"db_id": "demo", "question": "list people"})
    assert r.status_code == 502


def test_short_question_is_rejected(client):
    assert client.post("/api/query", json={"db_id": "demo", "question": "a"}).status_code == 422


def test_home_page_loads(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Text-to-SQL" in r.text
