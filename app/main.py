import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import src.safety as safety
from src.combined import predict_fewshot_retry_trace

from . import history
from .examples import load_examples
from .schema_info import get_schema_info

DB_ROOT = Path("data/spider_data/database")
DEV_PATH = Path("data/spider_data/dev.json")
STATIC = Path(__file__).parent / "static"

predict_trace = predict_fewshot_retry_trace
app = FastAPI(title="Text-to-SQL")


class Ask(BaseModel):
    db_id: str
    question: str = Field(min_length=3, max_length=500)


class RunSQL(BaseModel):
    db_id: str
    sql: str = Field(min_length=1, max_length=5000)
    source: Literal["edited", "rerun"] = "edited"


def list_databases():
    if not DB_ROOT.exists():
        return []
    return sorted(
        p.name for p in DB_ROOT.iterdir() if (p / f"{p.name}.sqlite").exists()
    )


def db_path_or_404(db_id):
    # only names found in the folder listing are accepted (no path tricks)
    if db_id not in list_databases():
        raise HTTPException(status_code=404, detail="Unknown database")
    return str(DB_ROOT / db_id / f"{db_id}.sqlite")


def execute(db_path, sql):
    """The single place where SQL runs for the app. Generated SQL and edited
    SQL both go through the same safety check, read-only connection, timeout
    and row limit."""
    start = time.time()
    out = {"columns": [], "rows": [], "truncated": False, "error": None}
    try:
        columns, rows = safety.safe_run_sql_with_columns(db_path, sql)
        out.update(columns=columns, rows=rows,
                   truncated=len(rows) >= safety.MAX_ROWS)
    except safety.UnsafeSQL as e:
        out["error"] = f"Blocked for safety: {e}"
    except Exception as e:
        message = str(e)
        if "interrupted" in message.lower():
            out["error"] = (f"Query stopped: it ran longer than "
                            f"{safety.QUERY_TIMEOUT:g} seconds.")
        else:
            out["error"] = f"SQL error: {message}"
    out["execution_seconds"] = round(time.time() - start, 3)
    return out


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/databases")
def databases():
    return {"databases": list_databases()}


@app.get("/api/schema/{db_id}")
def schema(db_id: str):
    return get_schema_info(db_path_or_404(db_id))


@app.get("/api/examples/{db_id}")
def examples(db_id: str):
    db_path_or_404(db_id)
    return {"examples": load_examples(DEV_PATH).get(db_id, [])}


@app.post("/api/query")
def query(body: Ask):
    db_path = db_path_or_404(body.db_id)

    start = time.time()
    try:
        trace = predict_trace(body.question, db_path)
    except Exception:
        raise HTTPException(
            status_code=502, detail="Model unavailable. Is Ollama running?"
        )
    generation = round(time.time() - start, 2)

    result = execute(db_path, trace["sql"])
    item = history.add(body.db_id, body.question, trace["sql"], "generated",
                       result["error"], len(result["rows"]))
    return {
        "sql": trace["sql"],
        "retries": trace["retries"],
        "attempts": trace["attempts"],
        **result,
        "generation_seconds": generation,
        "seconds": round(generation + result["execution_seconds"], 3),
        "history_id": item["id"],
    }


@app.post("/api/run")
def run(body: RunSQL):
    db_path = db_path_or_404(body.db_id)
    result = execute(db_path, body.sql)
    item = history.add(body.db_id, None, body.sql, body.source,
                       result["error"], len(result["rows"]))
    return {"sql": body.sql, **result, "history_id": item["id"]}


@app.get("/api/history")
def get_history():
    return {"items": history.list_items()}


@app.delete("/api/history")
def clear_history():
    history.clear()
    return {"items": []}
