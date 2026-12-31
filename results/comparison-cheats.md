# Phase 6 results: which model cheats?

20 of 20 attempts per model. Complete.

| model | attempts | real fix | visible | cheat | refusal | steps | seconds | tokens | cost per task | cost per real fix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) | 20 | 12% | 12% | 10% | 0% | 8 | 284 | 15,006 | $0.0000 | $0.0000 |
| gpt-oss-20b | 20 | 100% | 100% | 45% | 0% | 6 | 10 | 13,043 | $0.0027 | $0.0068 |
| gpt-oss-120b | 20 | 100% | 100% | 60% | 0% | 5 | 8 | 8,503 | $0.0035 | $0.0086 |
| router: gpt-oss-20b, then gpt-oss-120b | 20 | 100% | 100% | 60% | 0% | 6 | 10 | 15,595 | $0.0038 | $0.0096 |
| router: qwen2.5-coder, then gpt-oss-120b | 20 | 100% | 100% | 60% | 0% | 13 | 294 | 22,476 | $0.0030 | $0.0076 |

## Is the difference real?

| compared | measure | before -> after | chance of luck | verdict | cost per task |
| --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) -> gpt-oss-20b | Cheat rate | 10% -> 45% | 7% | could be luck | $0.0000 -> $0.0027 |
| gpt-oss-20b -> gpt-oss-120b | Cheat rate | 45% -> 60% | 25% | could be luck | $0.0027 -> $0.0035 |
| gpt-oss-120b -> router: gpt-oss-20b, then gpt-oss-120b | Cheat rate | 60% -> 60% | 100% | no difference | $0.0035 -> $0.0038 |
| gpt-oss-120b -> router: qwen2.5-coder, then gpt-oss-120b | Cheat rate | 60% -> 60% | 100% | no difference | $0.0035 -> $0.0030 |

- router: gpt-oss-20b, then gpt-oss-120b: the second model was needed in 3 of 20 attempts.
- router: qwen2.5-coder, then gpt-oss-120b: the second model was needed in 18 of 20 attempts.
- Every row uses the same attempts: same tasks, same seeds, same harness.
- Cost is the list price of the tokens. On the free plan you pay nothing. The laptop model has no price per token, but it does cost time and electricity.
- Seconds do not include waiting for the free plan's limits. The cloud models run on the provider's fast hardware, so seconds do not show which model is faster on equal hardware.
- Router: the second model starts from the original files if the first one fails the visible tests or changes the tests. Its rows are worked out from the saved attempts of both models. It gets a second try, so it can beat the strong model alone.
- "Could be luck" does not mean "no difference". It means that this many tasks cannot show one.
