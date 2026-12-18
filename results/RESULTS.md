# Results

Model: qwen2.5-coder:3b (Ollama, local, CPU only, context 8192)
Dataset: Spider dev, fixed random sample of 200 questions (seed 42, 18 databases) - eval/sample_200.json
Metric: execution accuracy (result sets compared; column order ignored, row order ignored unless gold SQL has ORDER BY, duplicates count)

| Version | Exec accuracy | Valid SQL | Avg latency | p95 latency |
|---|---|---|---|---|
| Baseline (full schema, single prompt) | 0.620 | 0.855 | 6.09 s | 10.3 s |
| + Error-retry (max 2) | 0.625 | 0.885 | 7.26 s | 21.34 s |
| Schema pruning only (keyword match) | 0.610 | 0.855 | 6.18 s | 15.95 s |
| Few-shot only (3 similar training questions) | 0.680 | 0.855 | 14.32 s | 24.98 s |

Run dates: baseline 2026-12-16 (laptop plugged in, sleep disabled), error-retry 2026-12-17, schema pruning and few-shot 2026-12-18
Raw data: results/baseline_sample200.json, results/retry_sample200.json, results/prune_sample200.json, results/fewshot_sample200.json

## Notes
- With 200 questions the 95% margin of error is about +/-7 points, so small gains are not conclusive. Final numbers for the best version are run on the full dev set.
- Error-retry: 29 questions retried, 6 became runnable, net gain of 1 correct answer (within noise). p95 latency roughly doubled.
- Schema pruning: 0.610 vs 0.620 baseline, within noise, so no measurable gain. Valid SQL unchanged. Not used in later versions.
- Few-shot: +6 points over baseline (12 more correct answers), the largest gain so far, close to the noise margin. Examples come from Spider train_spider.json only (different databases from dev, no leakage), picked by word overlap with the question. Latency more than doubled because the prompt is longer. Valid SQL unchanged.
- Earlier exploratory run on the first 200 dev questions (mostly 4 databases): 0.525 with a strict column-order comparer, 0.580 after switching to a column-order-insensitive comparer (official Spider behaviour). That sample was not representative, so it is not used for comparisons. Data: results/baseline_200.json, results/baseline_200_rescored.json.