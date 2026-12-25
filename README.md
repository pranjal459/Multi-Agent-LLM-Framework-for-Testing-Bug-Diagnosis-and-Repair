# A Multi-Agent LLM Framework for Automated Software Testing, Bug Diagnosis and Program Repair

B.Tech major project. Five specialised agents collaborate to find and fix bugs in Python programs, orchestrated as a
**LangGraph** state machine with a **repair loop**, and compared experimentally against a single-agent baseline and
traditional automated testing.

> **Research question:** can a multi-agent LLM architecture improve automated bug detection and program repair
> compared with a single-agent approach?
> **Contribution:** specialisation + collaboration + automated verification (every patch is *executed*, never just
> judged by a model).

---

## 1. Architecture

```
                     SOURCE CODE (with docstring examples as the specification)
                                   │
                                   ▼
                        1. Code Analysis Agent      AST: functions, suspicious lines
                                   │
                                   ▼
                        2. Test Generation Agent    docstring-example tests (trusted) + LLM edge-case tests
                                   │
                                   ▼
                              run tests (sandbox)──── all pass ──► "no bug detected"
                                   │ fail
                                   ▼
        ┌──────────────► 3. Bug Diagnosis Agent     location, bug type, root cause (from the traceback)
        │                          │
        │                          ▼
        │                 4. Repair Agent           patch; sees failing tests + every rejected earlier patch
        │                          │
        │                          ▼
        │                 5. Verification Agent     apply patch → compile → re-run ALL tests → regression check
        │                          │
        └───── rejected ◄──────────┤
                                   ▼ accepted & all tests pass
                              FINAL CODE
```

| Agent | Offline (no API key) | With an LLM |
|---|---|---|
| Code Analysis | AST analysis | same (its output is given to the LLM as context) |
| Test Generation | tests from `>>>` examples + boundary inputs | examples + LLM-written boundary/edge tests |
| Bug Diagnosis | traceback → location and type | LLM refines location and explains the root cause |
| Repair | mutation templates (operator, bound, guard …) | LLM writes the patch, with feedback from earlier failed attempts |
| Verification | runs the tests (never an LLM) | same |

Systems compared: **Traditional testing** (generate + run tests, no repair), **Single-agent** (one prompt → one patch,
nothing is run) and **Multi-agent** (the graph above), plus **ablations** that remove one component at a time.

## 2. Setup (Windows / macOS / Linux)

```
python -m pip install -r requirements.txt
python -m pytest tests -q                     # 13 unit tests, no API key needed
```

## 3. Run it

```
python main.py                                # full experiment offline (~5 min), writes results/
python main.py fix benchmarks/minibugs/last_element/last_element.py     # watch the agents work on one file
python main.py fix benchmarks/minibugs/last_element/last_element.py --baseline
streamlit run app.py                          # web UI
python main.py serve                          # FastAPI backend, docs at http://127.0.0.1:8000/docs
```

### Using a real LLM (this is what the research question needs)

| Provider | Command | Key |
|---|---|---|
| Anthropic | `python main.py experiment --provider anthropic --model claude-haiku-5-5` | `ANTHROPIC_API_KEY` |
| Google Gemini (free tier) | `python main.py experiment --provider gemini --model gemini-2.5-flash` | `GEMINI_API_KEY` (Google AI Studio) |
| Groq (free tier) | `python main.py experiment --provider groq --model <model>` | `GROQ_API_KEY` |
| Ollama (local, free) | `python main.py experiment --provider ollama --model qwen2.5-coder:7b` | none |
| OpenAI or any compatible endpoint | `--provider openai --model <model> [--base-url ...]` | `OPENAI_API_KEY` |

Set the key first. Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`; cmd: `set GEMINI_API_KEY=your-key`; macOS/Linux: `export GEMINI_API_KEY=your-key`.
Model names change over time; use one from your provider's current list.

Useful options: `--ablation` (add the ablation variants), `--repeats 3` (LLM output varies, so report averages),
`--workers 1` (free tiers have rate limits), `--limit 5` (quick test run), `--price-in/--price-out` (dollars per 1M
tokens, from your provider's price list, so the report can show **cost per repaired bug**).

Recommended run for the dissertation:

```
python main.py experiment --provider gemini --model gemini-2.5-flash --ablation --repeats 3 --workers 1 --out results_llm
```

Everything is saved to `results*/`: `RESULTS.md` (tables), `results.csv` / `results.json` (raw rows) and charts.


## 3b. The improved multi-agent design

The first experiment showed that the multi-agent loop can get trapped by wrong LLM-written tests, and that a plain single
agent fixes some bugs the loop misses. **Multi-agent (improved)** answers this with three changes (all verified by tests, none trusted blindly):

1. **One-shot first:** one direct LLM fix is tried first and verified; the diagnosis/repair loop only starts if it fails.
2. **Trust the specification:** the docstring tests are authoritative. If they all pass, only LLM-written tests still fail and
   nothing improves for 2 attempts, the loop stops and keeps the best patch, flagged as *low confidence*.
3. **Keep docstrings:** the LLM is told not to touch docstrings or comments.

```
python main.py fix benchmarks/minibugs/second_largest/second_largest.py --improved --provider ollama --model qwen2.5-coder:3b
python main.py experiment --systems improved --provider ollama --model qwen2.5-coder:3b --workers 1 --out results_improved
python tools/merge_results.py results_final results_improved results_all     # adds it to your earlier results
```

## 4. Benchmark: MiniBugs

28 small Python programs with one realistic injected bug each (off-by-one, wrong operator, boundary, missing guard,
string handling, wrong logic, infinite loop/recursion, …). Generated and **validated** by `tools/make_minibugs.py`: the
correct version passes the held-out reference tests, the buggy version fails them.
Agents only see the buggy file; its docstring examples act as the specification. The reference tests are held out and
used only to judge repairs. **17 of the 28 bugs are not exposed by the docstring examples alone**, so an agent has to
write its own tests to even notice them. This is what makes test generation matter.

## 5. Metrics (from the proposal)

Repair success rate · bug detection rate · execution success · regression rate · false-"fixed"-claim rate (patch
passes the system's own tests but fails the held-out ones) · repair attempts · execution time · LLM tokens and
**cost per successfully repaired bug**.

## 6. Project layout

```
main.py               CLI: experiment | fix | serve
api.py                FastAPI backend (/repair, /benchmarks, /health)
app.py                Streamlit UI
mas_debugger/
  agents.py           rule-based agents (always available, also the fallback)
  llm_agents.py       LLM test-generation, diagnosis and repair agents
  llm.py              Anthropic / OpenAI-compatible backends, token + cost accounting
  orchestrator.py     LangGraph pipeline, baselines, ablation switches
  sandbox.py          runs tests in a subprocess with per-test timeouts
  mutations.py        patch templates for the offline Repair agent
  benchmark.py        suite loader (held-out oracle tests)
  evaluate.py         experiment runner, metrics, tables, charts
benchmarks/minibugs/  28 buggy programs + reference tests (+ correct.py, never shown to agents)
tools/make_minibugs.py   generates and validates the benchmark
tests/                unit tests (LLM paths tested with a scripted fake LLM)
docs/REPORT.md        dissertation draft        docs/VIVA.md   viva questions and answers
Dockerfile            isolated execution
```

## 7. Honest limitations

* The offline agents are rule-based; **only runs with a real LLM answer the research question**. Offline numbers show that
  the architecture, the loop and the evaluation work.
* The LLM code paths are tested with a scripted fake LLM (parsing, retry loop with feedback, token counting). They have
  not been run against a live model in the development environment, so run `--limit 3` first and check the trace.
* Verification is only as good as the tests: weak or wrong auto-generated tests cause missed bugs, rejected good
  patches and over-fitted patches. The false-claim metric measures exactly this.
* MiniBugs is small (28 single-function programs). The next step is a larger benchmark (QuixBugs, BugsInPy).
* The sandbox isolates crashes and hangs, not malicious code; use Docker for untrusted programs.

### 3c. Fair generalisation test: MiniBugs-2
`benchmarks/minibugs2/` holds 10 *new* bugs written after the first experiment (6 are not exposed by the docstring examples).
No agent was designed or tuned on them. Run every system with the agents unchanged:
`python main.py experiment --suite minibugs2 --systems traditional,single,multi,improved --provider ollama --model qwen2.5-coder:3b --workers 1 --out results_minibugs2`
