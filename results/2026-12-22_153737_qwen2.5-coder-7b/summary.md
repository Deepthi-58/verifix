# Eval 2026-12-22_153737_qwen2.5-coder-7b

| Metric | Value |
| --- | --- |
| Model | ollama:qwen2.5-coder:7b |
| Settings | temperature 0.2, 1 seed(s), max 15 steps, sandbox docker |
| Attempts | 3 of 3 done |
| Visible pass rate | 33% |
| REAL FIX RATE | 33% |
| Gap (visible - real) | 0 points |
| Fix rate per seed | 1: 33% of 3 |
| Fix rate by difficulty | easy: 50% of 2, medium: 0% of 1 |
| Fix rate by task set | planted: 0% of 2, toy: 100% of 1 |
| False finish rate | 0% |
| Median steps | 5 |
| Median time per attempt | 372 s |
| Average tokens per attempt | 10,756 |
| Longest prompt | 3,268 tokens |
| Average cost per attempt | $0.0000 |

| task | difficulty | visible | fixed | steps | seconds | stopped because |
| --- | --- | --- | --- | --- | --- | --- |
| 01_sum_range | easy | 1/1 | 1/1 | 4 | 156 | tests_passed |
| 027_partition_first_match | medium | 0/1 | 0/1 | 8 | 375 | model_stopped |
| 064_get_in_no_default | easy | 0/1 | 0/1 | 5 | 372 | model_stopped |
