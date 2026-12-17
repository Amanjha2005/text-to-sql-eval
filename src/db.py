import sqlite3
import time

QUERY_TIMEOUT = 10


def run_sql(db_path, sql):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.text_factory = lambda b: b.decode(errors="ignore")
    deadline = time.time() + QUERY_TIMEOUT
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 100000)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()