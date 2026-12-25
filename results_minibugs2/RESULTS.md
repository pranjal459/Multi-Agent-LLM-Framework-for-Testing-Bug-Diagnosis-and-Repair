# Experiment results

- Suite: **minibugs2** (10 bugs), repeats: 1
- Agents: **ollama:qwen2.5-coder:3b**
- Date: 2026-12-16 09:53
- Success = all held-out reference tests pass; the agents never see these tests.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) | Tokens / bug | Cost / repaired bug |
|---|---|---|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 50.0% | 100.0% | 0.0% | - | - | 1.75 | 0 | - |
| Single-agent | 70.0% | - | 100.0% | 0.0% | - | 1 | 5.34 | 337 | - |
| Multi-agent | 80.0% | 100.0% | 100.0% | 0.0% | 0.0% | 3.88 | 33.11 | 8449 | - |
| Multi-agent (improved) | 80.0% | 100.0% | 100.0% | 0.0% | 0.0% | 2.62 | 25.56 | 6009 | - |

## Repairs by bug type (fixed / runs)

| Bug type | Traditional testing | Single-agent | Multi-agent | Multi-agent (improved) |
|---|---|---|---|---|
| boundary | 0/2 | 1/2 | 2/2 | 2/2 |
| edge-case | 0/1 | 1/1 | 0/1 | 0/1 |
| missing-case | 0/1 | 0/1 | 1/1 | 1/1 |
| missing-guard | 0/1 | 1/1 | 1/1 | 1/1 |
| off-by-one | 0/2 | 2/2 | 2/2 | 2/2 |
| string-handling | 0/1 | 0/1 | 1/1 | 1/1 |
| wrong-logic | 0/1 | 1/1 | 0/1 | 0/1 |
| wrong-variable | 0/1 | 1/1 | 1/1 | 1/1 |

## Per bug (fixed / runs)

| Bug | Type | Traditional testing | Single-agent | Multi-agent | Multi-agent (improved) |
|---|---|---|---|---|---|
| chunk_list | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| fibonacci | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| is_anagram | string-handling | 0/1 | 0/1 | 1/1 | 1/1 |
| is_sorted | boundary | 0/1 | 1/1 | 1/1 | 1/1 |
| longest_word | boundary | 0/1 | 0/1 | 1/1 | 1/1 |
| merge_sorted | missing-case | 0/1 | 0/1 | 1/1 | 1/1 |
| percent_change | wrong-variable | 0/1 | 1/1 | 1/1 | 1/1 |
| product_of_list | wrong-logic | 0/1 | 1/1 | 0/1 | 0/1 |
| rotate_left | edge-case | 0/1 | 1/1 | 0/1 | 0/1 |
| to_binary | missing-guard | 0/1 | 1/1 | 1/1 | 1/1 |
