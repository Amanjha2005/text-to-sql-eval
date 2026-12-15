import json
import sys
from collections import Counter

path = sys.argv[1] if len(sys.argv) > 1 else "results/baseline_200.json"
with open(path, encoding="utf-8") as f:
    data = json.load(f)

misses = [r for r in data["records"] if not r["hit"]]


def category(r):
    e = r["error"]
    if e:
        e = e.lower()
        if "no such column" in e:
            return "error: wrong column"
        if "no such table" in e:
            return "error: wrong table"
        if "syntax" in e:
            return "error: syntax"
        if "ambiguous" in e:
            return "error: ambiguous column"
        return "error: other"
    return "runs but wrong result"


counts = Counter(category(r) for r in misses)
print(f"{len(misses)} misses out of {len(data['records'])}")
for k, v in counts.most_common():
    print(f"  {v:3d}  {k}")

with open("results/failures.txt", "w", encoding="utf-8") as f:
    for i, r in enumerate(misses, 1):
        f.write(f"#{i} [{category(r)}] db={r['db_id']}\n")
        f.write(f"Q:    {r['question']}\n")
        f.write(f"GOLD: {r['gold_sql']}\n")
        f.write(f"PRED: {r['pred_sql']}\n")
        if r["error"]:
            f.write(f"ERR:  {r['error']}\n")
        f.write("\n")
print("Wrote results/failures.txt")