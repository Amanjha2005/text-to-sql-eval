"""In-memory query history for the local app (lost when the server stops)."""
import itertools
import threading
from collections import deque
from datetime import datetime

MAX_ITEMS = 50

_lock = threading.Lock()
_items = deque(maxlen=MAX_ITEMS)
_ids = itertools.count(1)


def add(db_id, question, sql, kind, error, row_count):
    item = {
        "id": next(_ids),
        "time": datetime.now().strftime("%H:%M:%S"),
        "db_id": db_id,
        "question": question,
        "sql": sql,
        "kind": kind,  # "generated", "edited" or "rerun"
        "error": error,
        "row_count": row_count,
    }
    with _lock:
        _items.appendleft(item)
    return item


def list_items():
    with _lock:
        return list(_items)


def clear():
    with _lock:
        _items.clear()
