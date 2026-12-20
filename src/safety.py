import re
import sqlite3
import time

from .db import QUERY_TIMEOUT

MAX_ROWS = 1000

FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create", "replace",
    "attach", "detach", "pragma", "vacuum", "reindex", "truncate",
}


class UnsafeSQL(ValueError):
    pass


def _strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", " ", sql)


def _strip_strings(sql):
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)
    return re.sub(r'"(?:[^"]|"")*"', '""', sql)


def check_sql(sql):
    """Raise UnsafeSQL unless sql is a single read-only SELECT/WITH query."""
    if not sql or not sql.strip():
        raise UnsafeSQL("empty query")
    body = _strip_strings(_strip_comments(sql)).strip().rstrip(";").strip()
    if ";" in body:
        raise UnsafeSQL("only one statement is allowed")
    tokens = re.findall(r"[a-z_]+", body.lower())
    if not tokens or tokens[0] not in ("select", "with"):
        raise UnsafeSQL("only SELECT queries are allowed")
    bad = FORBIDDEN & set(tokens)
    if bad:
        raise UnsafeSQL(f"forbidden keyword: {sorted(bad)[0]}")
    return True


def safe_run_sql_with_columns(db_path, sql, max_rows=MAX_ROWS):
    """Validate, then run read-only with a timeout and a row limit.
    Returns (column_names, rows)."""
    check_sql(sql)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.text_factory = lambda b: b.decode(errors="ignore")
    deadline = time.time() + QUERY_TIMEOUT
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 100000)
    try:
        cursor = con.execute(sql)
        columns = [d[0] for d in (cursor.description or [])]
        return columns, cursor.fetchmany(max_rows)
    finally:
        con.close()


def safe_run_sql(db_path, sql, max_rows=MAX_ROWS):
    return safe_run_sql_with_columns(db_path, sql, max_rows)[1]
