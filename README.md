# A Multi-Agent LLM Framework for Automated Software Testing, Bug Diagnosis and Program Repair

B.Tech major project (CSE, IET MJP Rohilkhand University). Five specialised agents cooperate to find and fix bugs in
Python programs. They are orchestrated as a **LangGraph** state machine with a repair loop, and compared against a
single-agent baseline and traditional automated testing.

## Live demo

**https://multi-agent-llm-framework-for-testing-bug-diagnosis-and-repair.streamlit.app/**

- The hosted demo uses the **Groq** API as the agents' LLM backend, with the model **`openai/gpt-oss-120b`**.
  Select backend `groq` and type that model name in the sidebar.
- The demo lets you choose from the 38 built-in benchmark bugs only (no custom code), because the system executes code.
- Groq's free tier is rate limited. If a run fails with a rate-limit error, wait a minute and try again, or choose
  the `offline` backend, which needs no API key.
- The experiments in the report were run **locally** with Ollama and `qwen2.5-coder:3b`, not with Groq (see Results).

## How it works

```
                 SOURCE CODE (docstring examples act as the specification)
                                   |
                        1. Code Analysis Agent       AST: functions, suspicious lines
                                   |
                        2. Test Generation Agent     docstring tests (trusted) + LLM edge-case tests
                                   |
                              run tests (sandbox) --- all pass --> "no bug detected"
                                   | fail
        +-------------> 3. Bug Diagnosis Agent      location, bug type, root cause
        |                          |
        |                 4. Repair Agent            patch, sees failing tests and rejected patches
        |                          |
        |                 5. Verification Agent      apply patch, compile, re-run ALL tests, regression check
        |                          |
        +----- rejected <----------+
                                   | accepted and all tests pass
                              FINAL CODE
```

The Verification agent never asks a model whether a fix is correct. It runs the code. Held-out reference tests judge
the final result and are never shown to any agent.

## Results (Qwen2.5-Coder 3B via Ollama, 38 bugs, one run each)

| System | Repaired | Repair success | Time per bug | Tokens per bug |
|---|---|---|---|---|
| Traditional testing | 0/38 | 0% | 2.7 s | 0 |
| Single agent | 30/38 | 78.9% | 5.4 s | 319 |
| Multi-agent (proposed) | 29/38 | 76.3% | 39.5 s | 7330 |
| Multi-agent (improved) | 31/38 | 81.6% | 27.2 s | 4521 |

- The multi-agent systems detected **100%** of the bugs; traditional testing detected 50%.
- The improved design uses about 38% fewer tokens than the original multi-agent design at similar accuracy.
- **No difference in repair success between the LLM systems is statistically significant** on this small benchmark,
  and every LLM result is a single run with a small model. The value of the multi-agent design here is detection and
  execution-based verification, not higher repair accuracy.
- The improved design was designed after seeing the first 28 bugs. The 10 unseen bugs (MiniBugs-2) are the fair test.

Full tables, charts and analysis are in `docs/REPORT.md` and the `results_final_38/` folder.

## Benchmark

Two suites of small Python programs, each with one injected bug: **MiniBugs** (28 bugs) and **MiniBugs-2**
(10 unseen bugs). Each suite is generated and validated so that the correct version passes the held-out tests and the
buggy version fails them. Generators are in `tools/`.

## Run it locally

```
python -m pip install -r requirements.txt
python -m pytest tests -q                       # 22 unit tests, no API key needed
streamlit run app.py                            # web UI
python main.py serve                            # FastAPI backend, docs at http://127.0.0.1:8000/docs
python main.py fix benchmarks/minibugs/last_element/last_element.py
python main.py experiment --provider ollama --model qwen2.5-coder:3b --workers 1 --out results_ollama
```

### LLM backends

| Provider | Flag | Key (environment variable) |
|---|---|---|
| Groq (used by the hosted demo) | `--provider groq --model openai/gpt-oss-120b` | `GROQ_API_KEY` |
| Ollama (local, used for the experiments) | `--provider ollama --model qwen2.5-coder:3b` | none |
| Google Gemini | `--provider gemini --model <model>` | `GEMINI_API_KEY` |
| Anthropic | `--provider anthropic --model <model>` | `ANTHROPIC_API_KEY` |
| OpenAI or compatible | `--provider openai --model <model>` | `OPENAI_API_KEY` |
| Offline (rule-based, no LLM) | `--provider offline` | none |

Keys are read from environment variables only. Never commit a key. `.env` files are git-ignored. Model names change over
time, so use one from your provider's current list.

## Deploying your own copy (Streamlit Community Cloud)

1. Fork this repo and sign in at share.streamlit.io with GitHub.
2. Create an app from the repo, with `app.py` as the main file.
3. In **Advanced settings → Secrets**, add:
   ```
   GROQ_API_KEY = "your-key"
   MAS_PUBLIC_DEMO = "1"
   ```
   `MAS_PUBLIC_DEMO = "1"` removes the custom-code option and makes `groq` the default backend.

## Project layout

```
main.py               CLI: experiment | fix | serve
api.py                FastAPI backend
app.py                Streamlit UI
mas_debugger/         agents, LLM backends, LangGraph orchestrator, sandbox, evaluation
benchmarks/           MiniBugs and MiniBugs-2 with held-out reference tests
tools/                benchmark generators, result merging, chart scripts
tests/                unit tests
docs/                 dissertation draft and viva notes
Dockerfile            isolated execution
```

## Limitations

- Small benchmark of single-function Python programs, one run per system, small local model.
- LLM-written tests can have wrong expectations (the oracle problem), which can mislead the repair loop.
- Results from `qwen2.5-coder:3b` may not carry over to larger models.
- Running model-written code is only safe in a sandbox. The demo restricts input to the built-in bugs for this reason.

## Author

Pranjal Yadav B.Tech CSE (2023-2027), IET MJP Rohilkhand University.
