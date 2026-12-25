# A Multi-Agent LLM Framework for Automated Software Testing, Bug Diagnosis and Program Repair

*B.Tech Major Project report: DRAFT. Sections marked **[TO COMPLETE]** need your own results or details
(student name, guide, references, LLM experiment numbers). Everything else describes the project as built and
contains real numbers produced by `python main.py`.*

---

## Abstract

Large Language Models (LLMs) can write and debug code, but a single LLM agent asked to analyse, test, diagnose, repair and
judge a program in one reply often produces wrong diagnoses, incomplete tests, or patches that look correct but fail when
executed. This project builds a multi-agent framework in which five specialised agents (Code Analysis, Test Generation, Bug
Diagnosis, Repair and Verification) collaborate through a LangGraph state machine with a repair loop. The Verification
agent never asks a model whether a fix is correct; it applies the patch, checks that it compiles, re-runs all tests and
checks for regressions. The framework is evaluated on a 28-bug benchmark against two baselines (traditional automated testing and a
single-agent "code → LLM → fix" approach) and through an ablation study, using held-out reference tests that no agent sees.
Metrics include repair success, detection rate, regression rate, false-claim rate, attempts, time, and cost per repaired bug.
**[TO COMPLETE: one sentence with your LLM-experiment result.]**

## 1. Introduction

Debugging consumes a large share of development time. Automated program repair tools search for patches and validate
them against tests; LLMs have recently made patch generation far more flexible. However, a patch that is *plausible* is
not necessarily *correct*, and an LLM cannot reliably tell the difference by reading code. This project asks whether
dividing the debugging workflow among specialised agents, and closing the loop with automated execution, improves results.

## 2. Problem statement

Software systems contain bugs that take considerable time to find, diagnose and repair. A single LLM agent can produce
incorrect diagnoses, incomplete tests, or fixes that introduce new errors. There is a need for systematic verification of
AI-generated repairs. This work proposes a multi-agent framework where specialised agents independently perform analysis,
test generation, diagnosis, repair and verification, and evaluates it experimentally against conventional and single-agent
approaches.

## 3. Research gap

* LLMs can generate incorrect fixes, and generated tests may miss edge cases.
* A single agent has to perform too many tasks at once.
* A patch may look correct but fail on execution, or introduce secondary bugs.
* AI-generated repairs need systematic, execution-based verification.

**Contribution:** specialisation + collaboration + automated verification, together with an evaluation protocol that judges
repairs with held-out tests and reports false claims, regressions and cost.

## 4. Objectives

Primary: develop a multi-agent LLM framework that automatically detects, diagnoses and repairs software bugs.
Secondary: (1) analyse source code automatically; (2) generate unit and edge-case tests; (3) detect failures by execution;
(4) diagnose root causes; (5) generate candidate patches; (6) verify patches automatically; (7) repeat repair when
verification fails; (8) compare with a single-agent baseline; (9) measure repair success, test-pass rate, time and cost;
(10) analyse limitations and failure cases.

## 5. Related work **[TO COMPLETE]**

Add 8–12 references on: automated program repair (generate-and-validate tools), LLM-based repair, LLM test generation,
multi-agent LLM systems, and the benchmarks Defects4J, BugsInPy, QuixBugs and SWE-bench. Do not cite anything you have not read.

## 6. System design

### 6.1 Architecture

```
SOURCE CODE → Code Analysis → Test Generation → run tests ─ pass → "no bug detected"
                                                    │ fail
                    ┌──────────────── Bug Diagnosis ◄┘
                    │                       │
                    │                    Repair  (sees failing tests + rejected earlier patches)
                    │                       │
                    └── rejected ◄──── Verification (apply, compile, re-run all tests, regression check)
                                            │ accepted and all tests pass
                                        FINAL CODE
```

### 6.2 The agents

| Agent | Input | Output | Implementation |
|---|---|---|---|
| Code Analysis | source | functions, parameters, docstring examples, ranked suspicious lines | Python `ast` |
| Test Generation | analysis + source | pytest tests | docstring examples (trusted) + LLM edge cases |
| Bug Diagnosis | source, failing tests, tracebacks | bug location, type, root cause | traceback parser + LLM |
| Repair | source, diagnosis, failures, history of rejected patches | candidate patch | LLM, or mutation templates offline |
| Verification | patch, test suite | accept / reject, regressions | sandboxed pytest run (no LLM) |

### 6.3 Orchestration

LangGraph `StateGraph` with nodes `analyze → generate_tests → run_tests → diagnose → repair → verify` and conditional edges:
after `run_tests` (no bug / cannot run / failing), after `repair` (patch produced or given up) and after `verify`
(fixed / attempt limit / retry). The state carries the current code, test report, diagnosis, history of rejected patches
and the attempt counter. The loop ends when all tests pass, no new patch exists, or the attempt budget (default 5) is used.

### 6.4 Sandbox

Generated code and tests are written to a temporary directory and run with pytest in a subprocess. Each test runs in a worker
thread with a timeout, so an infinite loop becomes an ordinary failure ("Timeout at file.py:LINE") and the Diagnosis agent
learns where the program hangs. The sandbox isolates crashes and hangs, not malicious code (Docker is provided for that).

### 6.5 LLM backends and cost accounting

Anthropic and any OpenAI-compatible endpoint (OpenAI, Gemini, Groq, local Ollama). Every call records input/output tokens;
with the provider's price list the experiment reports cost per successfully repaired bug. An offline mode with rule-based
agents lets the whole system run without any model.

## 7. Experimental setup

### 7.1 Benchmark: MiniBugs

28 single-function Python programs, each with one realistic injected bug: off-by-one (4), boundary (3), string handling (5),
wrong logic (4), wrong operator (3), wrong variable (2), and one each of missing guard, edge case, infinite loop,
infinite recursion, missing case, wrong init, wrong order. The benchmark is generated and validated by `tools/make_minibugs.py`:
the correct version passes the reference tests and the buggy version fails at least one. Agents see only the buggy file; its
docstring examples are the specification. **17 of the 28 bugs are not exposed by the docstring examples alone.**

### 7.2 Systems compared

* **Traditional testing (Baseline A):** analysis + generated tests, reports failures, never repairs.
* **Single-agent (Baseline B):** one prompt, one patch, applied without running any test.
* **Multi-agent (proposed):** the graph above.
* **Ablations:** no analysis hints, no extra tests (docstring examples only), no diagnosis, no feedback to the repairer, no repair loop (one attempt).

### 7.3 Evaluation protocol and metrics

A repair counts as successful only if **all held-out reference tests pass** (never shown to any agent). Metrics: repair
success rate; bug detection rate (the system's own tests failed on the buggy code); execution success; regression rate
(a reference test that passed on the buggy code now fails); false-claim rate (of the bugs the system reported fixed, how many
the held-out tests reject); attempts; time; tokens and cost per repaired bug. LLM output varies, so LLM experiments use
3 or more repeats.

## 8. Results

### 8.1 Offline run (rule-based agents, no LLM): real results

Command: `python main.py experiment --ablation`. 28 bugs, 1 run each.

| System | Repair success | Detection | Regression rate | False "fixed" claims | Avg attempts (fixed) | Avg time (s) |
|---|---|---|---|---|---|---|
| Traditional testing | 0.0% | 53.6% | 0.0% | n/a | n/a | 3.2 |
| Single-agent | 25.0% (7/28) | n/a | 28.6% | n/a | 1 | 0.0 |
| Multi-agent | 21.4% (6/28) | 53.6% | 0.0% | 25.0% (2 of 8) | 1.33 | 7.2 |
| Multi-agent: no analysis | 17.9% | 53.6% | 3.6% | 28.6% | 1.8 | 7.9 |
| Multi-agent: no extra tests | 17.9% | 39.3% | 0.0% | 0.0% | 1.4 | 6.1 |
| Multi-agent: no diagnosis | 21.4% | 53.6% | 0.0% | 14.3% | 1.33 | 8.5 |
| Multi-agent: no repair loop | 17.9% | 53.6% | 0.0% | 28.6% | 1 | 4.9 |

(Charts: `results/repair_success.png`, `ablation.png`, `per_bug.png`. Full tables: `results/RESULTS.md`.
One bug is 3.6 percentage points, so differences of one or two bugs are within noise.)

**What these numbers show**

1. **The verification loop prevents damage.** The unverified single agent broke previously working behaviour in 28.6% of runs
   (8 bugs); the multi-agent system never did (0%), because the Verification agent rejects patches that break a passing test.
2. **Detection is the bottleneck, not repair.** The multi-agent system found the bug in only 15 of 28 programs. For the other
   13 its tests all passed, so it correctly reported "no bug" on code that was in fact buggy. With docstring examples only
   (no extra tests) detection falls to 11/28 = 39.3%, exactly the number of bugs the specification exposes. Extra tests found
   four more. The single agent repaired `is_adult` and `withdraw` (boundary bugs) by a blind guess, which the multi-agent
   system could not repair because no test ever failed. The multi-agent system repaired `celsius_to_f`, which the single agent
   missed.
3. **Verification is only as good as the tests.** 2 of the 8 patches reported as fixed (`median`, `transpose`) passed the
   system's own tests but failed the held-out ones (over-fitted). In `withdraw`, the first patch was actually correct, but the
   automatically generated "must not raise" edge tests were themselves wrong, so the verifier saw no progress and rejected it.
4. **Template repair is limited.** String handling, wrong-logic and wrong-variable bugs (11 programs) were repaired by neither
   system. These need understanding of intent, which is where an LLM is expected to help.

**Conclusion of the offline run:** the architecture, loop, sandbox and evaluation work, and the verifier removes regressions,
but rule-based agents are too weak to show that multi-agent beats single-agent on repair success (21.4% vs 25.0%, a difference
of one bug). The research question needs LLM-backed agents.

### 8.2 LLM run **[TO COMPLETE]**

```
python main.py experiment --provider <anthropic|gemini|groq|ollama> --model <model> --ablation --repeats 3 --workers 1 --out results_llm
```

Paste the "Main comparison" and "Ablation" tables from `results_llm/RESULTS.md` here, with the charts, and the model name,
date, number of repeats and token prices used. Then answer: did multi-agent beat single-agent on repair success (mean ± std
over repeats)? Did the loop reduce regressions and false claims? Which ablation hurt most? What was the cost per repaired bug?

## 9. Discussion **[TO COMPLETE with LLM results]**

Points already supported by the offline run: (a) execution-based verification removes regressions; (b) test quality limits
detection, repair and the honesty of "fixed" claims; (c) noisy auto-generated tests can reject correct patches. Hypothesis to
test with an LLM: LLM-written boundary tests raise detection above 39%, and feedback from rejected patches raises repair success.

## 10. Limitations

* Small benchmark (28 single-function programs written for this project); results may not generalise.
* Offline agents are rule-based; the LLM code paths are unit-tested with a scripted fake LLM, and must be run with a real model to produce research results.
* Test generation can produce wrong expectations (oracle problem); there is no filter yet.
* Time-limit-based hang detection can mislabel a very slow but correct program; heavy machine load can change a result by a bug or so.
* Execution is not hardened against malicious code.

## 11. Future work

Larger benchmarks (QuixBugs, BugsInPy, SWE-bench subsets); multi-file projects; test-quality filtering against the specification;
self-consistency voting among generated tests; combining LLM patches with template patches; stronger models; fault localisation
with coverage (spectrum-based); regression test selection; web service deployment.

## 12. Conclusion

A working, tested multi-agent framework for testing, diagnosis and verified repair has been built with LangGraph, a
sandboxed executor, pluggable LLM backends, a validated benchmark, and an evaluation harness reporting the metrics proposed.
Offline results show the verification loop eliminates regressions and that test quality is the limiting factor.
**[TO COMPLETE: final conclusion with the LLM results.]**

## References **[TO COMPLETE]**

LangGraph documentation; pytest documentation; the benchmark and tool papers you cite in Section 5.
