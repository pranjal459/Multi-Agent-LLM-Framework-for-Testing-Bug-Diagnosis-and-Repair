"""Final charts + table for all 38 bugs (MiniBugs 28 + MiniBugs-2 10).  Run:  python tools/make_final_charts.py
Writes results_final_38/ (PNG charts + RESULTS_FINAL.md).  Numbers come from the two experiment tables (Qwen2.5-Coder 3B, 1 run each)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("results_final_38"); OUT.mkdir(exist_ok=True)
S = ["Traditional\ntesting", "Single-agent", "Multi-agent", "Multi-agent\n(improved)"]
C = ["#9aa0a6", "#f4a261", "#2a9d8f", "#264653"]
fixed28, fixed10 = [0, 23, 21, 23], [0, 7, 8, 8]
fixed38 = [a + b for a, b in zip(fixed28, fixed10)]
pct = lambda n, d: [100 * x / d for x in n]
tok28, tok10 = [0, 312, 6930, 3989], [0, 337, 8449, 6009]
time28, time10 = [3.06, 5.41, 41.71, 27.79], [1.75, 5.34, 33.11, 25.56]
w = lambda a, b: [(x * 28 + y * 10) / 38 for x, y in zip(a, b)]
tok38, time38 = w(tok28, tok10), w(time28, time10)
det, reg, fc = [50.0, 0, 100, 100], [5.3, 0, 0, 0], [0, 0, 0, 3.1]

def save(name): plt.tight_layout(); plt.savefig(OUT / name, dpi=150); plt.close()

# 1 repair success, all 38
fig, ax = plt.subplots(figsize=(7, 4.5))
b = ax.bar(S, pct(fixed38, 38), color=C)
for r, n in zip(b, fixed38): ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 1.5, f"{n}/38\n{100*n/38:.1f}%", ha="center")
ax.set_ylim(0, 105); ax.set_ylabel("Bugs repaired (%)"); ax.set_title("Repair success, all 38 bugs (held-out tests)")
save("1_repair_success_38.png")

# 2 per benchmark
import numpy as np
x = np.arange(4); fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(x - .27, pct(fixed28, 28), .27, label="MiniBugs (28)", color="#2a9d8f")
ax.bar(x, pct(fixed10, 10), .27, label="MiniBugs-2 (10 unseen)", color="#e9c46a")
ax.bar(x + .27, pct(fixed38, 38), .27, label="All 38", color="#264653")
ax.set_xticks(x); ax.set_xticklabels(S); ax.set_ylabel("Bugs repaired (%)"); ax.set_ylim(0, 105); ax.legend()
ax.set_title("Repair success per benchmark"); save("2_repair_by_benchmark.png")

# 3 trust metrics
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(x - .27, det, .27, label="Detection %", color="#2a9d8f")
ax.bar(x, reg, .27, label="Regression %", color="#e76f51")
ax.bar(x + .27, fc, .27, label="False 'fixed' claims %", color="#e9c46a")
ax.set_xticks(x); ax.set_xticklabels(S); ax.set_ylim(0, 110); ax.legend(); ax.set_title("Detection and reliability (all 38 bugs)")
save("3_detection_reliability.png")

# 4 cost
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.5))
a1.bar(S, tok38, color=C); a1.set_title("Tokens per bug"); a1.set_ylabel("tokens")
for i, v in enumerate(tok38): a1.text(i, v + 80, f"{v:.0f}", ha="center")
a2.bar(S, time38, color=C); a2.set_title("Time per bug"); a2.set_ylabel("seconds")
for i, v in enumerate(time38): a2.text(i, v + .6, f"{v:.1f}", ha="center")
save("4_cost_tokens_time.png")

# 5 efficiency scatter
fig, ax = plt.subplots(figsize=(6.5, 4.5))
for i, n in enumerate(["Single-agent", "Multi-agent", "Multi-agent (improved)"], 1):
    ax.scatter(tok38[i], pct(fixed38, 38)[i], s=140, color=C[i]); ax.annotate(n, (tok38[i], pct(fixed38, 38)[i]), xytext=(6, 6), textcoords="offset points")
ax.set_xlabel("Tokens per bug (lower = cheaper)"); ax.set_ylabel("Repair success (%)"); ax.set_ylim(60, 95); ax.set_xlim(0, 9000)
ax.set_title("Accuracy vs cost"); save("5_accuracy_vs_cost.png")

md = f"""# Final results: all 38 bugs (MiniBugs 28 + MiniBugs-2 10), Qwen2.5-Coder 3B, one run each

| System | Repair success | Detection | Regression | False claims | Time/bug | Tokens/bug |
|---|---|---|---|---|---|---|
""" + "\n".join(f"| {s.replace(chr(10),' ')} | {100*f/38:.1f}% ({f}/38) | {d:.0f}% | {r}% | {c}% | {t:.1f} s | {k:.0f} |"
                for s, f, d, r, c, t, k in zip(S, fixed38, det, reg, fc, time38, tok38)) + """

Differences of 1-2 bugs between the LLM systems are within noise. See charts 1-5 in this folder.

![](1_repair_success_38.png)
![](2_repair_by_benchmark.png)
![](3_detection_reliability.png)
![](4_cost_tokens_time.png)
![](5_accuracy_vs_cost.png)
"""
(OUT / "RESULTS_FINAL.md").write_text(md, encoding="utf-8")
print("Saved to", OUT.resolve())
