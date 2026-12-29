from .baseline import clean_sql
from .db import run_sql
from .fewshot import PROMPT, find_similar
from .llm import generate
from .retry import RETRY_PROMPT
from .schema import get_schema


def predict_fewshot_retry(question, db_path, max_retries=2):
    schema = get_schema(db_path)
    examples = "\n\n".join(
        f"Question: {text}\nSQL: {sql}" for _, text, sql in find_similar(question)
    )
    sql = clean_sql(generate(
        PROMPT.format(examples=examples, schema=schema, question=question)
    ))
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

def predict_fewshot_retry_trace(question, db_path, max_retries=2):
    """Same generation logic as predict_fewshot_retry, but also records every
    attempt (its SQL and the error it produced) so the web app can show it.
    The benchmark function above is left untouched on purpose."""
    schema = get_schema(db_path)
    examples = "\n\n".join(
        f"Question: {text}\nSQL: {sql}" for _, text, sql in find_similar(question)
    )
    sql = clean_sql(generate(
        PROMPT.format(examples=examples, schema=schema, question=question)
    ))
    attempts = []
    retries = 0
    while True:
        try:
            run_sql(db_path, sql)
            attempts.append({"sql": sql, "error": None})
            break
        except Exception as e:
            error = str(e)
            attempts.append({"sql": sql, "error": error})
        if retries >= max_retries:
            break
        sql = clean_sql(generate(RETRY_PROMPT.format(
            schema=schema, question=question, sql=sql, error=error)))
        retries += 1
    return {"sql": sql, "retries": retries, "attempts": attempts}
