import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import main

LOOP = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c"
BIG = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x<5000) SELECT x FROM c"


def fake_trace(sql="SELECT * FROM people", retries=0, attempts=None):
    attempts = attempts or [{"sql": sql, "error": None}]
    return lambda question, db: {"sql": sql, "retries": retries, "attempts": attempts}


@pytest.fixture
def client(tmp_path, monkeypatch):
    root = tmp_path / "database"
    (root / "demo").mkdir(parents=True)
    con = sqlite3.connect(root / "demo" / "demo.sqlite")
    con.execute("CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT)")
    con.execute("CREATE TABLE pets (pet_id INTEGER, owner INTEGER, "
                "FOREIGN KEY (owner) REFERENCES people(id))")
    con.executemany("INSERT INTO people VALUES (?, ?)", [(1, "a"), (2, "b"), (3, "c")])
    con.commit()
    con.close()
    (root / "empty_folder").mkdir()
    monkeypatch.setattr(main, "DB_ROOT", root)
    monkeypatch.setattr(main, "DEV_PATH", tmp_path / "dev.json")
    monkeypatch.setattr(main, "predict_trace", fake_trace())
    return TestClient(main.app)


def ask(client, question="list people", db="demo"):
    return client.post("/api/query", json={"db_id": db, "question": question})


def run(client, sql, **extra):
    return client.post("/api/run", json={"db_id": "demo", "sql": sql, **extra})


# ---- existing behaviour -------------------------------------------------

def test_lists_only_real_databases(client):
    assert client.get("/api/databases").json() == {"databases": ["demo"]}


def test_runs_query_and_returns_columns(client):
    d = ask(client).json()
    assert d["columns"] == ["id", "name"]
    assert len(d["rows"]) == 3
    assert d["error"] is None


def test_blocks_unsafe_generated_sql(client, monkeypatch):
    monkeypatch.setattr(main, "predict_trace", fake_trace("DROP TABLE people"))
    d = ask(client, "remove everyone").json()
    assert "Blocked" in d["error"]
    assert d["rows"] == []


def test_sql_error_is_reported(client, monkeypatch):
    monkeypatch.setattr(main, "predict_trace", fake_trace("SELECT nope FROM people"))
    assert ask(client).json()["error"].startswith("SQL error")


@pytest.mark.parametrize("db_id", ["missing", "../demo", "demo/../demo", "..\\demo"])
def test_unknown_or_tricky_database_is_rejected(client, db_id):
    assert ask(client, db=db_id).status_code == 404
    assert client.post("/api/run", json={"db_id": db_id, "sql": "SELECT 1"}).status_code == 404


def test_model_failure_gives_502(client, monkeypatch):
    def boom(q, db):
        raise ConnectionError("ollama down")
    monkeypatch.setattr(main, "predict_trace", boom)
    assert ask(client).status_code == 502


def test_short_question_is_rejected(client):
    assert ask(client, "a").status_code == 422


def test_home_page_loads(client):
    r = client.get("/")
    assert r.status_code == 200 and "Text-to-SQL" in r.text


# ---- timing and retry diagnostics ----------------------------------------

def test_response_has_split_timing(client):
    d = ask(client).json()
    assert d["generation_seconds"] >= 0
    assert d["execution_seconds"] >= 0
    assert d["seconds"] >= d["execution_seconds"]


def test_retry_diagnostics_are_returned(client, monkeypatch):
    attempts = [
        {"sql": "SELECT nope FROM people", "error": "no such column: nope"},
        {"sql": "SELECT name FROM people", "error": None},
    ]
    monkeypatch.setattr(main, "predict_trace",
                        fake_trace("SELECT name FROM people", 1, attempts))
    d = ask(client).json()
    assert d["retries"] == 1
    assert d["attempts"][0]["error"] == "no such column: nope"
    assert d["attempts"][1]["error"] is None
    assert d["columns"] == ["name"]


# ---- SQL editing: same pipeline, same limits ------------------------------

def test_edited_sql_runs(client):
    d = run(client, "SELECT count(*) FROM people").json()
    assert d["rows"] == [[3]]
    assert d["error"] is None


@pytest.mark.parametrize("sql", [
    "DROP TABLE people",
    "DELETE FROM people",
    "SELECT 1; DROP TABLE people",
    "PRAGMA table_info(people)",
    "ATTACH DATABASE 'x.db' AS x",
    "/* hide */ UPDATE people SET name = 'x'",
])
def test_edited_sql_is_blocked_like_generated_sql(client, sql):
    d = run(client, sql).json()
    assert "Blocked" in d["error"]
    assert d["rows"] == []
    # the table is untouched
    assert run(client, "SELECT count(*) FROM people").json()["rows"] == [[3]]


def test_edited_sql_has_a_row_limit(client):
    d = run(client, BIG).json()
    assert len(d["rows"]) == 1000
    assert d["truncated"] is True


def test_edited_sql_has_a_timeout(client, monkeypatch):
    monkeypatch.setattr("src.safety.QUERY_TIMEOUT", 0.3)
    d = run(client, LOOP).json()
    assert "ran longer than" in d["error"]
    assert d["rows"] == []


def test_generated_sql_has_the_same_timeout(client, monkeypatch):
    monkeypatch.setattr("src.safety.QUERY_TIMEOUT", 0.3)
    monkeypatch.setattr(main, "predict_trace", fake_trace(LOOP))
    assert "ran longer than" in ask(client).json()["error"]


def test_edited_sql_length_is_limited(client):
    assert run(client, "SELECT 1 " + " " * 6000).status_code == 422


def test_edit_endpoint_rejects_unknown_source(client):
    assert run(client, "SELECT 1", source="hacked").status_code == 422


# ---- history ---------------------------------------------------------------

def test_history_records_generated_edited_and_rerun(client):
    ask(client, "list people")
    run(client, "SELECT name FROM people")
    run(client, "SELECT name FROM people", source="rerun")
    items = client.get("/api/history").json()["items"]
    assert [i["kind"] for i in items] == ["rerun", "edited", "generated"]  # newest first
    assert items[2]["question"] == "list people"
    assert items[1]["question"] is None
    assert items[0]["row_count"] == 3


def test_history_keeps_errors_and_clears(client):
    run(client, "DROP TABLE people")
    items = client.get("/api/history").json()["items"]
    assert "Blocked" in items[0]["error"]
    assert client.delete("/api/history").json() == {"items": []}
    assert client.get("/api/history").json() == {"items": []}


# ---- schema explorer and examples --------------------------------------------

def test_schema_endpoint(client):
    tables = {t["name"]: t for t in client.get("/api/schema/demo").json()["tables"]}
    assert set(tables) == {"people", "pets"}
    assert {"name": "id", "type": "INTEGER", "primary_key": True} in tables["people"]["columns"]
    assert tables["pets"]["foreign_keys"] == [
        {"column": "owner", "ref_table": "people", "ref_column": "id"}]


def test_schema_unknown_database(client):
    assert client.get("/api/schema/missing").status_code == 404


def test_examples_come_from_dev_file(client, tmp_path):
    dev = [
        {"db_id": "demo", "question": "How many people are there?"},
        {"db_id": "demo", "question": "How many people are there ?"},
        {"db_id": "demo", "question": "List all pet owners."},
        {"db_id": "other", "question": "Something else"},
    ]
    (tmp_path / "dev.json").write_text(json.dumps(dev), encoding="utf-8")
    d = client.get("/api/examples/demo").json()
    assert d["examples"] == ["How many people are there?", "List all pet owners."]


def test_examples_empty_when_dev_file_missing(client):
    assert client.get("/api/examples/demo").json() == {"examples": []}
