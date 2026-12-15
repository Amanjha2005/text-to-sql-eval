# Results

Model: qwen2.5-coder:3b (Ollama, local, CPU only)
Dataset: Spider dev, first 200 questions
Metric: execution accuracy (result-set match; row order ignored unless gold SQL has ORDER BY)

| Version | Exec accuracy | Valid SQL | Avg latency | p95 latency |
|---|---|---|---|---|
| Baseline (full schema, single prompt) | 0.525 | 0.77 | 22.43 s | 7.85 s |

Run date: 2026-12-16
Raw data: results/baseline_200.json

Note: the laptop slept during this run, so the average latency is inflated by outliers. p95 is the reliable figure. Final versions will be rerun with sleep disabled.