# Final results: all 38 bugs (MiniBugs 28 + MiniBugs-2 10), Qwen2.5-Coder 3B, one run each

| System | Repair success | Detection | Regression | False claims | Time/bug | Tokens/bug |
|---|---|---|---|---|---|---|
| Traditional testing | 0.0% (0/38) | 50% | 5.3% | 0% | 2.7 s | 0 |
| Single-agent | 78.9% (30/38) | 0% | 0% | 0% | 5.4 s | 319 |
| Multi-agent | 76.3% (29/38) | 100% | 0% | 0% | 39.4 s | 7330 |
| Multi-agent (improved) | 81.6% (31/38) | 100% | 0% | 3.1% | 27.2 s | 4521 |

Differences of 1-2 bugs between the LLM systems are within noise. See charts 1-5 in this folder.

![](1_repair_success_38.png)
![](2_repair_by_benchmark.png)
![](3_detection_reliability.png)
![](4_cost_tokens_time.png)
![](5_accuracy_vs_cost.png)
