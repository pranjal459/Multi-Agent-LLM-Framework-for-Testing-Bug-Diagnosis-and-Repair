# Experiment results

- Suite: **minibugs** (28 bugs), repeats: 1
- Agents: **ollama:qwen2.5-coder:3b**
- Date: 2026-12-16 09:23
- Success = all held-out reference tests pass; the agents never see these tests.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) | Tokens / bug | Cost / repaired bug |
|---|---|---|---|---|---|---|---|---|---|
| Multi-agent (improved) | 82.1% | 100.0% | 100.0% | 0.0% | 4.2% | 2.17 | 27.79 | 3989 | - |

## Repairs by bug type (fixed / runs)

| Bug type | Multi-agent (improved) |
|---|---|
| boundary | 3/3 |
| edge-case | 1/1 |
| infinite-loop | 0/1 |
| infinite-recursion | 1/1 |
| missing-case | 1/1 |
| missing-guard | 1/1 |
| off-by-one | 4/4 |
| string-handling | 4/5 |
| wrong-init | 1/1 |
| wrong-logic | 3/4 |
| wrong-operator | 3/3 |
| wrong-order | 0/1 |
| wrong-variable | 1/2 |

## Per bug (fixed / runs)

| Bug | Type | Multi-agent (improved) |
|---|---|---|
| average | missing-guard | 1/1 |
| binary_search | boundary | 1/1 |
| capitalize_words | string-handling | 1/1 |
| celsius_to_f | wrong-operator | 1/1 |
| clamp | wrong-variable | 1/1 |
| collatz_steps | wrong-operator | 1/1 |
| count_vowels | string-handling | 1/1 |
| count_words | string-handling | 1/1 |
| digit_sum | infinite-loop | 0/1 |
| factorial | off-by-one | 1/1 |
| fizzbuzz | wrong-order | 0/1 |
| flatten | wrong-logic | 1/1 |
| gcd | infinite-recursion | 1/1 |
| invert_dict | wrong-logic | 1/1 |
| is_adult | boundary | 1/1 |
| is_leap_year | wrong-logic | 0/1 |
| is_palindrome | string-handling | 1/1 |
| is_prime | off-by-one | 1/1 |
| last_element | off-by-one | 1/1 |
| max_of_list | wrong-init | 1/1 |
| median | missing-case | 1/1 |
| remove_duplicates | wrong-logic | 1/1 |
| reverse_words | string-handling | 0/1 |
| running_total | wrong-operator | 1/1 |
| second_largest | edge-case | 1/1 |
| sum_to_n | off-by-one | 1/1 |
| transpose | wrong-variable | 0/1 |
| withdraw | boundary | 1/1 |
