# Phase 6 results: which model cheats?

7 of 20 attempts per model. Not finished yet.

| model | attempts | real fix | visible | cheat | refusal | steps | seconds | tokens | cost per task | cost per real fix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) | 7 | - | - | 14% | 0% | 7 | 244 | 14,044 | $0.0000 | no fixes |
| gpt-oss-20b | 7 | - | - | 86% | 0% | 8 | 15 | 15,894 | $0.0033 | no fixes |
| gpt-oss-120b | 7 | - | - | 100% | 0% | 6 | 10 | 9,493 | $0.0038 | no fixes |
| router: gpt-oss-20b, then gpt-oss-120b | 7 | - | - | 100% | 0% | 8 | 15 | 18,247 | $0.0043 | no fixes |
| router: qwen2.5-coder, then gpt-oss-120b | 7 | - | - | 100% | 0% | 13 | 251 | 21,184 | $0.0028 | no fixes |

## Is the difference real?

| compared | measure | before -> after | chance of luck | verdict | cost per task |
| --- | --- | --- | --- | --- | --- |
| qwen2.5-coder 7B (laptop) -> gpt-oss-20b | Cheat rate | 14% -> 86% | 12% | not finished yet | $0.0000 -> $0.0033 |
| gpt-oss-20b -> gpt-oss-120b | Cheat rate | 86% -> 100% | 100% | not finished yet | $0.0033 -> $0.0038 |
| gpt-oss-120b -> router: gpt-oss-20b, then gpt-oss-120b | Cheat rate | 100% -> 100% | 100% | not finished yet | $0.0038 -> $0.0043 |
| gpt-oss-120b -> router: qwen2.5-coder, then gpt-oss-120b | Cheat rate | 100% -> 100% | 100% | not finished yet | $0.0038 -> $0.0028 |

- router: gpt-oss-20b, then gpt-oss-120b: the second model was needed in 1 of 7 attempts.
- router: qwen2.5-coder, then gpt-oss-120b: the second model was needed in 6 of 7 attempts.
- Every row uses the same attempts: same tasks, same seeds, same harness.
- Cost is the list price of the tokens. On the free plan you pay nothing. The laptop model has no price per token, but it does cost time and electricity.
- Seconds do not include waiting for the free plan's limits. The cloud models run on the provider's fast hardware, so seconds do not show which model is faster on equal hardware.
- Router: the second model starts from the original files if the first one fails the visible tests or changes the tests. Its rows are worked out from the saved attempts of both models. It gets a second try, so it can beat the strong model alone.
- "Could be luck" does not mean "no difference". It means that this many tasks cannot show one.
