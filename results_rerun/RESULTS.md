# Experiment results

- Suite: **minibugs** (3 bugs), repeats: 1
- Agents: **ollama:qwen2.5-coder:3b**
- Date: 2026-12-16 08:14
- Success = all held-out reference tests pass; the agents never see these tests.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) | Tokens / bug | Cost / repaired bug |
|---|---|---|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 33.3% | 100.0% | 0.0% | - | - | 1.47 | 0 | - |
| Single-agent | 100.0% | - | 100.0% | 0.0% | - | 1 | 5.8 | 229 | - |
| Multi-agent | 100.0% | 100.0% | 100.0% | 0.0% | 0.0% | 3.33 | 23.76 | 7083 | - |

## Repairs by bug type (fixed / runs)

| Bug type | Traditional testing | Single-agent | Multi-agent |
|---|---|---|---|
| string-handling | 0/2 | 2/2 | 2/2 |
| wrong-variable | 0/1 | 1/1 | 1/1 |

## Per bug (fixed / runs)

| Bug | Type | Traditional testing | Single-agent | Multi-agent |
|---|---|---|---|---|
| count_vowels | string-handling | 0/1 | 1/1 | 1/1 |
| count_words | string-handling | 0/1 | 1/1 | 1/1 |
| transpose | wrong-variable | 0/1 | 1/1 | 1/1 |
