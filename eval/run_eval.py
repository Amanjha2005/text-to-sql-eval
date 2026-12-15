import json
import sqlite3
import sys
import time
from collections import Counter
from itertools import permutations
from src.baseline import predict

ROOT = "data/spider_data"
QUERY_TIMEOUT = 10


def run_sql(db_path, sql):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.text_factory = lambda b: b.decode(errors="ignore")
    deadline = time.time() + QUERY_TIMEOUT
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 100000)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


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


def main(n):
    with open(f"{ROOT}/dev.json", encoding="utf-8") as f:
        dev = json.load(f)[:n]

    hits = 0
    valid = 0
    latencies = []
    records = []

    for i, ex in enumerate(dev, 1):
        db = f"{ROOT}/database/{ex['db_id']}/{ex['db_id']}.sqlite"
        gold_rows = run_sql(db, ex["query"])

        start = time.time()
        pred_sql = predict(ex["question"], db)
        latencies.append(time.time() - start)

        hit = False
        error = None
        try:
            pred_rows = run_sql(db, pred_sql)
            valid += 1
            hit = same_result(pred_rows, gold_rows, ex["query"])
        except Exception as e:
            error = str(e)

        hits += hit
        records.append({
            "db_id": ex["db_id"],
            "question": ex["question"],
            "gold_sql": ex["query"],
            "pred_sql": pred_sql,
            "hit": hit,
            "error": error,
        })
        print(f"[{i}/{len(dev)}] {'OK  ' if hit else 'MISS'} {ex['question']}")

    latencies.sort()
    p95 = latencies[max(0, int(0.95 * len(latencies)) - 1)]
    summary = {
        "questions": len(dev),
        "execution_accuracy": round(hits / len(dev), 3),
        "valid_sql_rate": round(valid / len(dev), 3),
        "avg_latency_s": round(sum(latencies) / len(latencies), 2),
        "p95_latency_s": round(p95, 2),
    }

    out_path = f"results/baseline_{len(dev)}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "records": records}, f, indent=2)

    print("\nSUMMARY:", summary)
    print("Saved to", out_path)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)