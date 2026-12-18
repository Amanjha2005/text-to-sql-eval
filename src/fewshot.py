import json
import re
from functools import lru_cache

from .baseline import clean_sql
from .llm import generate
from .schema import get_schema

TRAIN_PATH = "data/spider_data/train_spider.json"

PROMPT = """You are a SQLite expert. Given the schema, write one SQL query that answers the question. Return only the SQL, nothing else.

Here are solved examples from OTHER databases. Copy their style, not their table names.

{examples}

Schema:
{schema}

Question: {question}
SQL:"""


def words(text):
    return set(re.findall(r"[a-z]+", text.lower()))


@lru_cache(maxsize=1)
def load_examples():
    with open(TRAIN_PATH, encoding="utf-8") as f:
        train = json.load(f)
    return [(words(ex["question"]), ex["question"], ex["query"]) for ex in train]


def find_similar(question, k=3):
    q = words(question)

    def score(example):
        w = example[0]
        return len(q & w) / (len(q | w) or 1)

    return sorted(load_examples(), key=score, reverse=True)[:k]


def predict_fewshot(question, db_path):
    examples = "\n\n".join(
        f"Question: {text}\nSQL: {sql}" for _, text, sql in find_similar(question)
    )
    prompt = PROMPT.format(
        examples=examples, schema=get_schema(db_path), question=question
    )
    return clean_sql(generate(prompt))