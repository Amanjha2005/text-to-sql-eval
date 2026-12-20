# Error analysis

Final system: few-shot (3 similar training questions) + error-retry (max 2) on the full Spider dev set.
Result: 749 of 1034 correct (0.724). Raw data: `results/final_fewshot_retry_dev.json`.

![Results chart](results_chart.png)

## Where the 285 wrong answers come from

| Group | Count | Share of misses |
|---|---|---|
| Query crashed with `no such column` | 89 | 31% |
| Query crashed for another reason (4 `no such table`, 1 aggregate misuse) | 5 | 2% |
| Ran, but a join was missing | 51 | 18% |
| Ran, but an extra join was added | 30 | 11% |
| Ran, wrong `DISTINCT` | 24 | 8% |
| Ran, subquery / `ORDER BY` / `GROUP BY` mismatch | 17 | 6% |
| Ran, other wrong rows (values, columns, conditions) | 69 | 24% |

## Findings

1. **Invented column names are the biggest single failure** (89 of 285). Retry fixed 52 queries, but the 94 queries that still crash after two retries are almost all this type. The model repeats the same mistake when it sees the same schema again.
2. **Accuracy drops with query complexity:** no join 0.83 (544 questions), one join 0.69 (284), subquery 0.53 (159), two or more joins 0.36 (47).
3. **Weakest databases:** `car_1` 0.45 (92 questions), `world_1` 0.55 (120), `dog_kennels` 0.61 (82). Strongest: `voter_1`, `poker_player` (0.97), `singer` (0.93).
4. **Retry is useful but limited:** of 146 retried questions, 52 started to run and only 32 ended up correct.

## What to try next

- Sample column values in the prompt, to help with wrong values and casing.
- List valid column names in the retry prompt, or ask for a corrected query that uses only listed columns.
- Pick few-shot examples with embeddings instead of word overlap, and use more examples for hard queries.
- A larger model (7B) is the most likely big gain, but it is slower on CPU.
