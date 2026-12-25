# Experiment results

- Suite: **minibugs** (28 bugs), repeats: 1
- Agents: **ollama:qwen2.5-coder:3b**
- Date: 2026-12-16 07:55
- Success = all held-out reference tests pass; the agents never see these tests.

## Main comparison

| System | Repair success | Detection | Exec. success | Regression rate | False 'fixed' claims | Avg attempts (fixed) | Avg time (s) | Tokens / bug | Cost / repaired bug |
|---|---|---|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 50.0% | 96.4% | 7.1% | - | - | 3.06 | 0 | - |
| Single-agent | 82.1% | - | 100.0% | 0.0% | - | 1 | 5.41 | 312 | - |
| Multi-agent | 75.0% | 100.0% | 100.0% | 0.0% | 0.0% | 3.05 | 41.71 | 6930 | - |
| Multi-agent (improved) | 82.1% | 100.0% | 100.0% | 0.0% | 4.2% | 2.17 | 27.79 | 3989 | - |

## Repairs by bug type (fixed / runs)

| Bug type | Traditional testing | Single-agent | Multi-agent | Multi-agent (improved) |
|---|---|---|---|---|
| boundary | 0/3 | 2/3 | 3/3 | 3/3 |
| edge-case | 0/1 | 1/1 | 0/1 | 1/1 |
| infinite-loop | 0/1 | 0/1 | 0/1 | 0/1 |
| infinite-recursion | 0/1 | 0/1 | 1/1 | 1/1 |
| missing-case | 0/1 | 1/1 | 1/1 | 1/1 |
| missing-guard | 0/1 | 1/1 | 1/1 | 1/1 |
| off-by-one | 0/4 | 4/4 | 4/4 | 4/4 |
| string-handling | 0/5 | 4/5 | 3/5 | 4/5 |
| wrong-init | 0/1 | 1/1 | 1/1 | 1/1 |
| wrong-logic | 0/4 | 4/4 | 3/4 | 3/4 |
| wrong-operator | 0/3 | 3/3 | 3/3 | 3/3 |
| wrong-order | 0/1 | 1/1 | 0/1 | 0/1 |
| wrong-variable | 0/2 | 1/2 | 1/2 | 1/2 |

## Per bug (fixed / runs)

| Bug | Type | Traditional testing | Single-agent | Multi-agent | Multi-agent (improved) |
|---|---|---|---|---|---|
| average | missing-guard | 0/1 | 1/1 | 1/1 | 1/1 |
| binary_search | boundary | 0/1 | 0/1 | 1/1 | 1/1 |
| capitalize_words | string-handling | 0/1 | 1/1 | 1/1 | 1/1 |
| celsius_to_f | wrong-operator | 0/1 | 1/1 | 1/1 | 1/1 |
| clamp | wrong-variable | 0/1 | 1/1 | 0/1 | 1/1 |
| collatz_steps | wrong-operator | 0/1 | 1/1 | 1/1 | 1/1 |
| count_vowels | string-handling | 0/1 | 1/1 | 1/1 | 1/1 |
| count_words | string-handling | 0/1 | 1/1 | 1/1 | 1/1 |
| digit_sum | infinite-loop | 0/1 | 0/1 | 0/1 | 0/1 |
| factorial | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| fizzbuzz | wrong-order | 0/1 | 1/1 | 0/1 | 0/1 |
| flatten | wrong-logic | 0/1 | 1/1 | 1/1 | 1/1 |
| gcd | infinite-recursion | 0/1 | 0/1 | 1/1 | 1/1 |
| invert_dict | wrong-logic | 0/1 | 1/1 | 1/1 | 1/1 |
| is_adult | boundary | 0/1 | 1/1 | 1/1 | 1/1 |
| is_leap_year | wrong-logic | 0/1 | 1/1 | 0/1 | 0/1 |
| is_palindrome | string-handling | 0/1 | 0/1 | 0/1 | 1/1 |
| is_prime | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| last_element | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| max_of_list | wrong-init | 0/1 | 1/1 | 1/1 | 1/1 |
| median | missing-case | 0/1 | 1/1 | 1/1 | 1/1 |
| remove_duplicates | wrong-logic | 0/1 | 1/1 | 1/1 | 1/1 |
| reverse_words | string-handling | 0/1 | 1/1 | 0/1 | 0/1 |
| running_total | wrong-operator | 0/1 | 1/1 | 1/1 | 1/1 |
| second_largest | edge-case | 0/1 | 1/1 | 0/1 | 1/1 |
| sum_to_n | off-by-one | 0/1 | 1/1 | 1/1 | 1/1 |
| transpose | wrong-variable | 0/1 | 0/1 | 1/1 | 0/1 |
| withdraw | boundary | 0/1 | 1/1 | 1/1 | 1/1 |
