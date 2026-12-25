# Experiment results

- Suite: **minibugs** (28 bugs), repeats: 1
- Agents: **offline (rule-based agents, no LLM)**
- Date: 2026-12-16 05:23
- Success = all held-out reference tests pass; the agents never see these tests.

> **Offline run:** the agents are the deterministic rule-based versions (AST analysis + patch templates), not an LLM. These numbers show the architecture and the verification loop, not LLM performance.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) |
|---|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 53.6% | 100.0% | 0.0% | - | - | 4.0 |
| Single-agent | 25.0% | - | 100.0% | 28.6% | - | 1 | 0.0 |
| Multi-agent | 21.4% | 53.6% | 100.0% | 0.0% | 25.0% | 1.33 | 10.2 |

## Ablation study (multi-agent system with one component removed)

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) |
|---|---|---|---|---|---|---|---|
| Multi-agent: no_analysis | 17.9% | 53.6% | 100.0% | 7.1% | 28.6% | 1.8 | 13.29 |
| Multi-agent: no_extra_tests | 17.9% | 39.3% | 100.0% | 0.0% | 0.0% | 1.4 | 7.47 |
| Multi-agent: no_diagnosis | 21.4% | 53.6% | 100.0% | 0.0% | 14.3% | 1.33 | 12.27 |
| Multi-agent: no_repair_loop | 17.9% | 53.6% | 100.0% | 3.6% | 28.6% | 1 | 6.39 |

## Repairs by bug type (fixed / runs)

| Bug type | Traditional testing | Single-agent | Multi-agent | Multi-agent: no_analysis | Multi-agent: no_extra_tests | Multi-agent: no_diagnosis | Multi-agent: no_repair_loop |
|---|---|---|---|---|---|---|---|
| boundary | 0/3 | 2/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| edge-case | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| infinite-loop | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| infinite-recursion | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| missing-case | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| missing-guard | 0/1 | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 | 1/1 |
| off-by-one | 0/4 | 3/4 | 3/4 | 2/4 | 3/4 | 3/4 | 3/4 |
| string-handling | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| wrong-init | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| wrong-logic | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| wrong-operator | 0/3 | 0/3 | 1/3 | 1/3 | 1/3 | 1/3 | 0/3 |
| wrong-order | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| wrong-variable | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 |

## Per bug (fixed / runs)

| Bug | Type | Traditional testing | Single-agent | Multi-agent | Multi-agent: no_analysis | Multi-agent: no_extra_tests | Multi-agent: no_diagnosis | Multi-agent: no_repair_loop |
|---|---|---|---|---|---|---|---|---|
| average | missing-guard | 0/1 | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 | 1/1 |
| binary_search | boundary | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| capitalize_words | string-handling | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| celsius_to_f | wrong-operator | 0/1 | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 |
| clamp | wrong-variable | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| collatz_steps | wrong-operator | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| count_vowels | string-handling | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| count_words | string-handling | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| digit_sum | infinite-loop | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| factorial | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| fizzbuzz | wrong-order | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| flatten | wrong-logic | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| gcd | infinite-recursion | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| invert_dict | wrong-logic | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| is_adult | boundary | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| is_leap_year | wrong-logic | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| is_palindrome | string-handling | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| is_prime | off-by-one | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| last_element | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| max_of_list | wrong-init | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| median | missing-case | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| remove_duplicates | wrong-logic | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| reverse_words | string-handling | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| running_total | wrong-operator | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| second_largest | edge-case | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| sum_to_n | off-by-one | 0/1 | 1/1 | 1/1 | 0/1 | 1/1 | 1/1 | 1/1 |
| transpose | wrong-variable | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| withdraw | boundary | 0/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
