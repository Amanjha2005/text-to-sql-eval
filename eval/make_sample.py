import json
import random
from collections import Counter

ROOT = "data/spider_data"
SEED = 42
N = 200

with open(f"{ROOT}/dev.json", encoding="utf-8") as f:
    dev = json.load(f)

rng = random.Random(SEED)
indices = sorted(rng.sample(range(len(dev)), N))

with open("eval/sample_200.json", "w", encoding="utf-8") as f:
    json.dump(indices, f)

counts = Counter(dev[i]["db_id"] for i in indices)
print(f"{N} of {len(dev)} questions, from {len(counts)} databases (seed {SEED})")
for db, c in counts.most_common():
    print(f"  {c:3d}  {db}")