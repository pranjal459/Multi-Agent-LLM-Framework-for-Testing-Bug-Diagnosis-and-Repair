# Viva preparation: Multi-Agent LLM Framework for Testing, Bug Diagnosis and Repair

## 30-second summary
"My project is a framework where five specialised AI agents work together to find and fix bugs: one analyses the code,
one writes tests, one diagnoses a failing test, one writes a patch, and one verifies the patch by actually running the
tests. They are connected with LangGraph as a loop: if verification fails, the repair agent tries again with feedback.
I compare it with a single-agent baseline and with plain automated testing on a benchmark of 28 bugs, using held-out
tests to judge, and I ran an ablation study to see which agent matters."

## Why multi-agent instead of one LLM?
One agent must analyse, test, diagnose, fix and judge in a single reply, and it can produce a patch that *looks* right
but fails. Splitting the work gives each agent a narrow job and its own prompt, and, most important, lets a
**non-LLM verifier** (the Verification agent) execute the result and send failures back into the loop.

## Questions you may be asked

**1. Why does the Verification agent run code instead of asking the LLM if the fix is correct?**
An LLM can say "looks correct" when it is not. Running the tests is objective. It also checks that the patch
compiles and that no previously passing test now fails (regression check).

**2. How do you know a repair is really correct? Your own tests could be weak.**
That is exactly why success is judged by *held-out reference tests* that no agent ever sees. If a system says "fixed" but
the held-out tests fail, I count it as a **false claim** (an over-fitted patch). This is a metric in my results.

**3. What is the research question and your contribution?**
Whether a multi-agent architecture improves detection and repair over a single agent. Contribution: specialisation +
collaboration + automated verification, together with an evaluation framework (ablation, cost per repaired bug).

**4. What does each agent do?**
Analysis (AST: functions, risky lines) → Test generation (docstring examples + edge cases) → Diagnosis (location, type,
cause from the traceback) → Repair (patch, told which earlier patches failed) → Verification (apply, compile, re-run,
regression check).

**5. Why LangGraph?**
The workflow has loops and conditional branches (test pass/fail, verified/not verified, attempt limit). LangGraph models
that directly as nodes and conditional edges.

**6. What is the baseline and what is the ablation?**
Baseline A: traditional testing (generates and runs tests, cannot repair). Baseline B: single agent, one prompt, patch
applied without running anything. Ablation: the multi-agent system with one part removed (no analysis, no extra tests,
no diagnosis, no feedback, no repair loop) to see which part helps.

**7. Which benchmark did you use and why?**
MiniBugs: 28 programs with one realistic bug each, with held-out tests, validated automatically (correct version passes,
buggy version fails). It is small, so the next step is a bigger public benchmark (QuixBugs, BugsInPy). 17 of the 28 bugs
are *not* exposed by the docstring examples, so test generation is really needed.

**8. Which metrics?**
Repair success, bug detection rate, execution success, regression rate, false-claim rate, attempts, time, tokens and
cost per repaired bug.

**9. What did you find?** (use your numbers from `results/RESULTS.md`)
Offline (rule-based agents): the pipeline works, but detection is the bottleneck: bugs that the specification examples do
not expose are never found, and noisy auto-generated tests can make the verifier reject a correct patch. That is why the LLM
test generator and diagnosis matter. LLM results: run the LLM experiment and report the table.

**10. What are the limitations?**
Small benchmark, single-function Python programs; test quality limits verification; LLM output varies (so repeat runs);
the sandbox protects against crashes and hangs but not malicious code.

**11. How do you handle an infinite loop in buggy code?**
Every test runs in a worker thread with a timeout. A hang is reported as a failed test ("Timeout at file.py:LINE"), so the
Diagnosis agent even knows where it hangs.

**12. How do you control cost?**
Token counts are recorded per call; with the provider's prices I report cost per successfully repaired bug. The attempt
budget limits the loop.

**13. What would you do next?**
Bigger benchmark (QuixBugs/BugsInPy), multi-file programs, test-quality filtering (reject tests that disagree with the
specification), larger models, and repair of failures reported from real GitHub issues (SWE-bench style).

## One-line answers
* *Is it using an LLM?* "Yes, the agents call an LLM; it also has an offline mode with rule-based agents so it always runs."
* *What is the novelty?* "Verified repair loop with specialised agents plus an evaluation with held-out tests and ablation."
* *What is a false claim?* "The system said fixed, but the hidden tests say otherwise."
