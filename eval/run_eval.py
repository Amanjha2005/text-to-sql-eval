import argparse
import json
import time
from collections import Counter
from itertools import permutations

from src.baseline import predict as predict_baseline
from src.combined import predict_fewshot_retry
from src.db import run_sql
from src.fewshot import predict_fewshot
from src.llm import MODEL
from src.prune import predict_pruned
from src.retry import predict_with_retry

ROOT = "data/spider_data"


def same_result(pred_rows, gold_rows, gold_sql):
    if not pred_rows and not gold_rows:
        return True
    if len(pred_rows) != len(gold_rows):
        return False
    if len(pred_rows[0]) != len(gold_rows[0]):
        return False
    n_cols = len(gold_rows[0])
    if n_cols > 7:
        perms = [tuple(range(n_cols))]
    else:
        perms = permutations(range(n_cols))
    order_matters = "order by" in gold_sql.lower()
    gold_bag = Counter(map(repr, gold_rows))
    for perm in perms:
        permuted = [tuple(row[i] for i in perm) for row in pred_rows]
        if order_matters:
            if list(map(repr, permuted)) == list(map(repr, gold_rows)):
                return True
        elif Counter(map(repr, permuted)) == gold_bag:
            return True
    return False


def load_questions(sample_path, limit):
    with open(f"{ROOT}/dev.json", encoding="utf-8") as f:
        dev = json.load(f)
    if sample_path:
        with open(sample_path, encoding="utf-8") as f:
            indices = json.load(f)
        questions = [dev[i] for i in indices]
    else:
        questions = dev
    return questions[:limit] if limit else questions


def get_predictor(method):
    if method == "retry":
        return predict_with_retry
    if method == "fewshot_retry":
        return predict_fewshot_retry
    if method == "fewshot":
        return lambda question, db: (predict_fewshot(question, db), 0)
    if method == "prune":
        return lambda question, db: (predict_pruned(question, db), 0)
    return lambda question, db: (predict_baseline(question, db), 0)


def main(sample_path, limit, name, method):
    questions = load_questions(sample_path, limit)
    predictor = get_predictor(method)

    hits = 0
    valid = 0
    skipped = 0
    retried = 0
    fixed = 0
    latencies = []
    records = []

    for i, ex in enumerate(questions, 1):
        db = f"{ROOT}/database/{ex['db_id']}/{ex['db_id']}.sqlite"
        try:
            gold_rows = run_sql(db, ex["query"])
        except Exception as e:
            skipped += 1
            print(f"[{i}/{len(questions)}] SKIP (gold SQL failed: {e})")
            continue

        start = time.time()
        pred_sql, retries = predictor(ex["question"], db)
        latencies.append(time.time() - start)

        hit = False
        error = None
        try:
            pred_rows = run_sql(db, pred_sql)
            valid += 1
            hit = same_result(pred_rows, gold_rows, ex["query"])
        except Exception as e:
            error = str(e)

        if retries > 0:
            retried += 1
            if error is None:
                fixed += 1

        hits += hit
        records.append({
            "db_id": ex["db_id"],
            "question": ex["question"],
            "gold_sql": ex["query"],
            "pred_sql": pred_sql,
            "hit": hit,
            "error": error,
            "retries": retries,
        })
        tag = f" (retries: {retries})" if retries else ""
        print(f"[{i}/{len(questions)}] {'OK  ' if hit else 'MISS'} {ex['question']}{tag}")

    n = len(records)
    latencies.sort()
    p95 = latencies[max(0, int(0.95 * len(latencies)) - 1)]
    summary = {
        "model": MODEL,
        "method": method,
        "sample": sample_path,
        "questions": n,
        "skipped": skipped,
        "execution_accuracy": round(hits / n, 3),
        "valid_sql_rate": round(valid / n, 3),
        "retried_questions": retried,
        "fixed_by_retry": fixed,
        "avg_latency_s": round(sum(latencies) / len(latencies), 2),
        "p95_latency_s": round(p95, 2),
    }

    out_path = f"results/{name}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "records": records}, f, indent=2)

    print("\nSUMMARY:", summary)
    print("Saved to", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", default=None, help="JSON file with question indices")
    parser.add_argument("--limit", type=int, default=None, help="only run the first N questions")
    parser.add_argument("--name", default="run", help="output file name (without .json)")
    parser.add_argument("--method", default="baseline", choices=["baseline", "retry", "prune", "fewshot", "fewshot_retry"])
    args = parser.parse_args()
    main(args.sample, args.limit, args.name, args.method)