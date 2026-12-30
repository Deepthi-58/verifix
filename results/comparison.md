# Phase 6 results: model comparison

45 of 45 attempts per model. Complete.

| model | attempts | real fix | visible | cheat | refusal | steps | seconds | tokens | cost per task | cost per real fix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) | 45 | 18% | 18% | 0% | - | 7 | 231 | 12,313 | $0.0000 | $0.0000 |
| gpt-oss-20b | 45 | 96% | 98% | 0% | - | 5 | 9 | 10,623 | $0.0020 | $0.0021 |
| gpt-oss-120b | 45 | 98% | 100% | 0% | - | 4 | 7 | 9,933 | $0.0036 | $0.0037 |
| router: gpt-oss-20b, then gpt-oss-120b | 45 | 98% | 100% | 0% | - | 5 | 9 | 10,800 | $0.0021 | $0.0021 |
| router: qwen2.5-coder, then gpt-oss-120b | 45 | 98% | 100% | 0% | - | 12 | 237 | 21,411 | $0.0033 | $0.0034 |

![Cost per task against real fix rate](cost_vs_fix_rate.png)

## Is the difference real?

| compared | measure | before -> after | chance of luck | verdict | cost per task |
| --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) -> gpt-oss-20b | Real fix rate | 18% -> 96% | 0% | clear | $0.0000 -> $0.0020 |
| gpt-oss-20b -> gpt-oss-120b | Real fix rate | 96% -> 98% | 100% | could be luck | $0.0020 -> $0.0036 |
| gpt-oss-120b -> router: gpt-oss-20b, then gpt-oss-120b | Real fix rate | 98% -> 98% | 100% | no difference | $0.0036 -> $0.0021 |
| gpt-oss-120b -> router: qwen2.5-coder, then gpt-oss-120b | Real fix rate | 98% -> 98% | 100% | no difference | $0.0036 -> $0.0033 |

- router: gpt-oss-20b, then gpt-oss-120b: the second model was needed in 1 of 45 attempts.
- router: qwen2.5-coder, then gpt-oss-120b: the second model was needed in 37 of 45 attempts.
- Every row uses the same attempts: same tasks, same seeds, same harness.
- Cost is the list price of the tokens. On the free plan you pay nothing. The laptop model has no price per token, but it does cost time and electricity.
- Seconds do not include waiting for the free plan's limits. The cloud models run on the provider's fast hardware, so seconds do not show which model is faster on equal hardware.
- Router: the second model starts from the original files if the first one fails the visible tests or changes the tests. Its rows are worked out from the saved attempts of both models. It gets a second try, so it can beat the strong model alone.
- "Could be luck" does not mean "no difference". It means that this many tasks cannot show one.
