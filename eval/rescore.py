import json
import sys

from eval.run_eval import ROOT, run_sql, same_result

path = sys.argv[1] if len(sys.argv) > 1 else "results/baseline_200.json"
with open(path, encoding="utf-8") as f:
    data = json.load(f)

hits = 0
changed = []
for r in data["records"]:
    db = f"{ROOT}/database/{r['db_id']}/{r['db_id']}.sqlite"
    gold_rows = run_sql(db, r["gold_sql"])
    hit = False
    try:
        pred_rows = run_sql(db, r["pred_sql"])
        hit = same_result(pred_rows, gold_rows, r["gold_sql"])
    except Exception:
        pass
    if hit != r["hit"]:
        changed.append(r["question"])
    r["hit"] = hit
    hits += hit

n = len(data["records"])
print(f"rescored accuracy: {hits}/{n} = {hits / n:.3f}")
print(f"{len(changed)} questions changed from MISS to OK")
for q in changed:
    print("  -", q)

out = path.replace(".json", "_rescored.json")
data["summary"]["execution_accuracy"] = round(hits / n, 3)
with open(out, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
print("Saved to", out)