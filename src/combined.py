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