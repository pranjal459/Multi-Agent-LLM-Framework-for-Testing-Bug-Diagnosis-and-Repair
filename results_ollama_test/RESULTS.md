# Experiment results

- Suite: **minibugs** (3 bugs), repeats: 1
- Agents: **ollama:qwen2.5-coder:3b**
- Date: 2026-12-16 07:24
- Success = all held-out reference tests pass; the agents never see these tests.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) | Tokens / bug | Cost / repaired bug |
|---|---|---|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 66.7% | 100.0% | 0.0% | - | - | 1.89 | 0 | - |
| Single-agent | 100.0% | - | 100.0% | 0.0% | - | 1 | 7.29 | 301 | - |
| Multi-agent | 100.0% | 100.0% | 100.0% | 0.0% | - | 5 | 40.46 | 9415 | - |

## Repairs by bug type (fixed / runs)

| Bug type | Traditional testing | Single-agent | Multi-agent |
|---|---|---|---|
| boundary | 0/1 | 1/1 | 1/1 |
| missing-guard | 0/1 | 1/1 | 1/1 |
| string-handling | 0/1 | 1/1 | 1/1 |

## Per bug (fixed / runs)

| Bug | Type | Traditional testing | Single-agent | Multi-agent |
|---|---|---|---|---|
| average | missing-guard | 0/1 | 1/1 | 1/1 |
| binary_search | boundary | 0/1 | 1/1 | 1/1 |
| capitalize_words | string-handling | 0/1 | 1/1 | 1/1 |
