# Results

Model: qwen2.5-coder:3b (Ollama, local, CPU only, context 8192)
Dataset: Spider dev, fixed random sample of 200 questions (seed 42, 18 databases) - eval/sample_200.json
Metric: execution accuracy (result sets compared; column order ignored, row order ignored unless gold SQL has ORDER BY, duplicates count)

| Version | Exec accuracy | Valid SQL | Avg latency | p95 latency |
|---|---|---|---|---|
| Baseline (full schema, single prompt) | 0.620 | 0.855 | 6.09 s | 10.3 s |

Run date: 2026-12-16 (laptop plugged in, sleep disabled)
Raw data: results/baseline_sample200.json

## Notes
- With 200 questions the 95% margin of error is about +/-7 points, so small gains are not conclusive. Final numbers for the best version are run on the full dev set.
- Earlier exploratory run on the first 200 dev questions (mostly 4 databases): 0.525 with a strict column-order comparer, 0.580 after switching to a column-order-insensitive comparer (official Spider behaviour). That sample was not representative, so it is not used for comparisons. Data: results/baseline_200.json, results/baseline_200_rescored.json.