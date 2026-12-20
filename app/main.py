import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.combined import predict_fewshot_retry
from src.safety import MAX_ROWS, UnsafeSQL, safe_run_sql_with_columns

DB_ROOT = Path("data/spider_data/database")
STATIC = Path(__file__).parent / "static"

predict = predict_fewshot_retry
app = FastAPI(title="Text-to-SQL")


class Ask(BaseModel):
    db_id: str
    question: str = Field(min_length=3, max_length=500)


def list_databases():
    if not DB_ROOT.exists():
        return []
    return sorted(
        p.name for p in DB_ROOT.iterdir() if (p / f"{p.name}.sqlite").exists()
    )


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/databases")
def databases():
    return {"databases": list_databases()}


@app.post("/api/query")
def query(body: Ask):
    # only names found in the folder listing are accepted (no path tricks)
    if body.db_id not in list_databases():
        raise HTTPException(status_code=404, detail="Unknown database")
    db_path = str(DB_ROOT / body.db_id / f"{body.db_id}.sqlite")

    start = time.time()
    try:
        sql, retries = predict(body.question, db_path)
    except Exception:
        raise HTTPException(
            status_code=502, detail="Model unavailable. Is Ollama running?"
        )

    result = {"sql": sql, "retries": retries, "columns": [], "rows": [],
              "truncated": False, "error": None}
    try:
        columns, rows = safe_run_sql_with_columns(db_path, sql)
        result.update(columns=columns, rows=rows, truncated=len(rows) >= MAX_ROWS)
    except UnsafeSQL as e:
        result["error"] = f"Blocked for safety: {e}"
    except Exception as e:
        result["error"] = f"SQL error: {e}"
    result["seconds"] = round(time.time() - start, 2)
    return result
