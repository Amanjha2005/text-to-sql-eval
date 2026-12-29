import sqlite3


def _quote(name):
    return '"' + name.replace('"', '""') + '"'


def get_schema_info(db_path):
    """Tables, columns (with types and primary keys) and foreign keys."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        names = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        tables = []
        for name in names:
            columns = [
                {"name": r[1], "type": r[2] or "", "primary_key": bool(r[5])}
                for r in con.execute(f"PRAGMA table_info({_quote(name)})")
            ]
            foreign_keys = [
                {"column": r[3], "ref_table": r[2], "ref_column": r[4]}
                for r in con.execute(f"PRAGMA foreign_key_list({_quote(name)})")
            ]
            tables.append({"name": name, "columns": columns,
                           "foreign_keys": foreign_keys})
        return {"tables": tables}
    finally:
        con.close()
