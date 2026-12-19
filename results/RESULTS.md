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
| Few-shot + error-retry (max 2) | 0.715 | 0.890 | 13.06 s | 27.82 s |

Run dates: baseline 2026-12-16 (laptop plugged in, sleep disabled), error-retry 2026-12-17, schema pruning and few-shot 2026-12-18, few-shot + error-retry 2026-12-19
Raw data: results/baseline_sample200.json, results/retry_sample200.json, results/prune_sample200.json, results/fewshot_sample200.json, results/fewshot_retry_sample200.json

## Final result (full Spider dev set, 1034 questions)

Method: few-shot (3 similar training questions) + error-retry (max 2). Run date 2026-12-19. Raw data: results/final_fewshot_retry_dev.json

| Metric | Value |
|---|---|
| Execution accuracy | 0.724 (about 749 of 1034; 95% margin about +/-2.7 points) |
| Valid SQL | 0.909 |
| Questions retried | 146 (52 became runnable) |
| Avg / p95 latency | 13.23 s / 29.04 s |

On the 200-question sample the same method scored 0.715, consistent with this result.

## Notes
- With 200 questions the 95% margin of error is about +/-7 points, so small gains are not conclusive. The best version was confirmed on the full dev set (see above).
- Error-retry on the baseline prompt: 29 questions retried, 6 became runnable, net gain of 1 correct answer (within noise). p95 latency roughly doubled.
- Schema pruning: 0.610 vs 0.620 baseline, within noise, so no measurable gain. Valid SQL unchanged. Not used in later versions.
- Few-shot: +6 points over baseline (fixed 26 questions, broke 14). Examples come from Spider train_spider.json only (different databases from dev, no leakage), picked by word overlap with the question. Latency more than doubled because the prompt is longer.
- Few-shot + retry: 0.715, the best version (+9.5 points over baseline, +3.5 over few-shot alone). 29 questions retried, 7 became runnable, and valid SQL rose by the same 7. Retry helps much more once few-shot is in place, because 25 of the 64 few-shot misses were made-up column names. Latency is noisy between runs.
- Earlier exploratory run on the first 200 dev questions (mostly 4 databases): 0.525 with a strict column-order comparer, 0.580 after switching to a column-order-insensitive comparer (official Spider behaviour). That sample was not representative, so it is not used for comparisons. Data: results/baseline_200.json, results/baseline_200_rescored.json.