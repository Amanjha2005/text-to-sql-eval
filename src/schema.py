import sqlite3

def get_schema(db_path):
    con = sqlite3.connect(db_path)
    rows = con.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
    ).fetchall()
    con.close()
    return "\n".join(r[0] for r in rows)