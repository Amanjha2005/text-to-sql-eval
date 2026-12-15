# Results

Model: qwen2.5-coder:3b (Ollama, local, CPU only)
Dataset: Spider dev, first 200 questions
Metric: execution accuracy (result sets compared; column order ignored, row order ignored unless gold SQL has ORDER BY, duplicates count)

| Version | Exec accuracy | Valid SQL | Avg latency | p95 latency |
|---|---|---|---|---|
| Baseline (full schema, single prompt) | 0.580 | 0.77 | 22.43 s | 7.85 s |

Run date: 2026-12-16
Raw data: results/baseline_200.json (original run), results/baseline_200_rescored.json (rescored)

Scoring note: the original run used a stricter comparer that required identical column order (0.525). It was replaced with a column-order-insensitive comparer matching the official Spider evaluator, and the saved predictions were rescored without rerunning the model (11 questions changed from MISS to OK).

Latency note: the laptop slept during this run, so average latency is inflated by outliers. p95 is the reliable figure. Final versions will be rerun with sleep disabled.

Sample note: the first 200 dev questions come from only about 4 databases. Later versions use a fixed random sample across all dev databases.