import re
from .schema import get_schema
from .llm import generate

PROMPT = """You are a SQLite expert. Given the schema, write one SQL query that answers the question. Return only the SQL, nothing else.

Schema:
{schema}

Question: {question}
SQL:"""


def clean_sql(text):
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1)
    else:
        m = re.search(r"\b(select|with)\b", text, re.IGNORECASE)
        if m:
            text = text[m.start():]
    return text.strip().split(";")[0].strip() + ";"


def predict(question, db_path):
    schema = get_schema(db_path)
    raw = generate(PROMPT.format(schema=schema, question=question))
    return clean_sql(raw)