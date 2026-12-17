import re
import sqlite3
from .baseline import PROMPT, clean_sql
from .llm import generate
IGNORE = {"id", "name", "the", "of", "a", "an", "in", "is", "for", "to"}


def words(text):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    parts = re.findall(r"[a-z]+", text.lower())
    return {p.rstrip("s") for p in parts if p not in IGNORE}


def get_pruned_schema(question, db_path):
    con = sqlite3.connect(db_path)
    tables = dict(con.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
    ).fetchall())

    links = {t: set() for t in tables}
    lookup = {t.lower(): t for t in tables}
    matched = set()
    q = words(question)

    for t in tables:
        cols = [r[1] for r in con.execute(f'PRAGMA table_info("{t}")')]
        if q & words(" ".join([t] + cols)):
            matched.add(t)
        for fk in con.execute(f'PRAGMA foreign_key_list("{t}")'):
            other = lookup.get(fk[2].lower())
            if other:
                links[t].add(other)
                links[other].add(t)
    con.close()

    keep = set(matched)
    for t in matched:
        keep |= links[t]

    if len(tables) <= 3 or not keep:
        keep = set(tables)
    return "\n".join(sql for t, sql in tables.items() if t in keep)
    

def predict_pruned(question, db_path):
    schema = get_pruned_schema(question, db_path)
    return clean_sql(generate(PROMPT.format(schema=schema, question=question)))