from .baseline import PROMPT, clean_sql
from .db import run_sql
from .llm import generate
from .schema import get_schema

RETRY_PROMPT = """You are a SQLite expert. The SQL query below failed. Fix it.
Use only the tables and columns that appear in the schema. Return only the corrected SQL, nothing else.

Schema:
{schema}

Question: {question}

Failed SQL:
{sql}

SQLite error:
{error}

Corrected SQL:"""


def predict_with_retry(question, db_path, max_retries=2):
    schema = get_schema(db_path)
    sql = clean_sql(generate(PROMPT.format(schema=schema, question=question)))
    retries = 0
    while retries < max_retries:
        try:
            run_sql(db_path, sql)
            break
        except Exception as e:
            error = str(e)
        sql = clean_sql(generate(RETRY_PROMPT.format(
            schema=schema, question=question, sql=sql, error=error)))
        retries += 1
    return sql, retries