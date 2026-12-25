"""Command-line entry point.

  python main.py                          run the full experiment offline (no API key needed)
  python main.py experiment [options]     run the experiment (add --provider ... to use an LLM)
  python main.py fix FILE.py [options]    repair one Python file and show the agent trace
  python main.py serve                    start the FastAPI backend (http://localhost:8000/docs)

LLM options (all commands):  --provider offline|anthropic|gemini|groq|ollama|openai  --model NAME
Examples:
  python main.py experiment --provider anthropic --model claude-haiku-5-5 --ablation --repeats 3
  python main.py experiment --provider gemini --model gemini-2.5-flash
  python main.py experiment --provider ollama --model qwen2.5-coder:7b
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from mas_debugger.benchmark import load_suite
from mas_debugger.evaluate import (ExperimentAborted, SystemSpec, console_table, now, run_experiment, save,
                                   summarise)
from mas_debugger.llm import make_llm
from mas_debugger.orchestrator import (ABLATIONS, IMPROVED, Event, MultiAgentPipeline, PipelineConfig,
                                       SingleAgentBaseline, TraditionalTestingBaseline)

ROOT = Path(__file__).parent
for _stream in (sys.stdout, sys.stderr):  # Windows consoles are not UTF-8 by default
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def add_llm_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--provider", default=os.environ.get("MAS_PROVIDER", "offline"),
                   help="offline (rule-based agents, default) | anthropic | gemini | groq | ollama | openai")
    p.add_argument("--model", default=os.environ.get("MAS_MODEL"), help="model name for the provider")
    p.add_argument("--base-url", default=None, help="override the OpenAI-compatible endpoint")
    p.add_argument("--api-key-env", default=None, help="name of the env var that holds the API key")
    p.add_argument("--max-attempts", type=int, default=5, help="repair-loop budget (default 5)")


def llm_factory(args):
    make_llm(args.provider, args.model, args.base_url, args.api_key_env)  # fail fast on missing key / model
    return lambda: make_llm(args.provider, args.model, args.base_url, args.api_key_env)


def show(ev: Event) -> None:
    print(f"  [{ev.agent}] {ev.message}")


def cmd_fix(args) -> int:
    path = Path(args.file)
    code = path.read_text(encoding="utf-8")
    llm = llm_factory(args)()
    cfg = PipelineConfig(max_attempts=args.max_attempts)
    if args.improved:
        cfg = PipelineConfig(max_attempts=args.max_attempts, **IMPROVED)
    system = SingleAgentBaseline(llm) if args.baseline else MultiAgentPipeline(llm, cfg)
    print(f"\n{system.system} system on {path.name}  (agents: {llm.name if llm else 'offline rule-based'})\n")
    res = system.run(code, path.stem, on_event=show)
    print("\n--- patch ---")
    print(res.diff or "(no change)")
    if llm:
        u = res.usage
        print(f"LLM usage: {u.calls} calls, {u.input_tokens} input + {u.output_tokens} output tokens")
    if args.out:
        Path(args.out).write_text(res.final_code, encoding="utf-8")
        print(f"repaired code written to {args.out}")
    if res.success is None:
        print("(single-agent baseline never verifies its patch)")
    return 0 if res.success is not False else 1


def cmd_experiment(args) -> int:
    factory = llm_factory(args)
    offline = args.provider in ("offline", "none", "")
    bugs = load_suite(args.suite)
    if args.bugs:
        wanted = set(args.bugs.split(","))
        bugs = [b for b in bugs if b.name in wanted]
    if args.limit:
        bugs = bugs[:args.limit]
    base = dict(max_attempts=args.max_attempts)

    specs = [
        SystemSpec("Traditional testing", lambda: TraditionalTestingBaseline(PipelineConfig(**base))),
        SystemSpec("Single-agent", lambda: SingleAgentBaseline(factory() if not offline else None)),
        SystemSpec("Multi-agent", lambda: MultiAgentPipeline(factory() if not offline else None,
                                                             PipelineConfig(**base), "Multi-agent")),
        SystemSpec("Multi-agent (improved)", lambda: MultiAgentPipeline(factory() if not offline else None,
                                                                        PipelineConfig(**base, **IMPROVED),
                                                                        "Multi-agent (improved)")),
    ]
    if args.systems:
        keys = {"traditional": "Traditional testing", "single": "Single-agent", "multi": "Multi-agent",
                "improved": "Multi-agent (improved)"}
        wanted_systems = {keys[k] for k in args.systems.split(",") if k in keys}
        specs = [s for s in specs if s.label in wanted_systems]
    if args.ablation:
        for name, change in ABLATIONS.items():
            if name == "full" or (offline and name == "no_feedback"):
                continue
            label = f"Multi-agent: {name}"
            specs.append(SystemSpec(label, (lambda n=name, c=change, lb=label: MultiAgentPipeline(
                factory() if not offline else None, PipelineConfig(**{**base, **c}), lb)), group="ablation"))

    backend = "offline (rule-based agents, no LLM)" if offline else f"{args.provider}:{args.model}"
    print(f"Suite {args.suite}: {len(bugs)} bugs x {len(specs)} systems x {args.repeats} repeat(s); agents: {backend}\n")

    def progress(i, n, row):
        mark = "FIXED " if row["repaired"] else "failed"
        print(f"  [{i:>3}/{n}] {row['bug']:<18} {row['system']:<32} {mark} {row['time_s']:>5}s")

    prices = (args.price_in, args.price_out)
    rows = run_experiment(bugs, specs, args.repeats, args.workers, prices, progress)
    summary = summarise(rows)
    print("\n" + console_table(summary))
    crashed = [r for r in rows if r["error"]]
    if crashed:
        print(f"\nWARNING: {len(crashed)} of {len(rows)} runs crashed (counted as failed repairs). "
              f"First error: {crashed[0]['error']}\nThese results are NOT reliable; fix the cause and rerun.")
    meta = {"suite": args.suite, "repeats": args.repeats, "backend": backend, "date": now(),
            "prices_per_1M_tokens": {"input": args.price_in, "output": args.price_out}}
    out = Path(args.out)
    save(rows, summary, meta, out)
    print(f"\nSaved {out}/RESULTS.md, results.csv, results.json and charts (*.png)")
    return 0


def cmd_serve(args) -> int:
    import uvicorn
    uvicorn.run("api:app", host=args.host, port=args.port, reload=False)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-agent LLM framework for testing, diagnosis and repair")
    sub = parser.add_subparsers(dest="cmd")

    fix = sub.add_parser("fix", help="repair a single Python file")
    fix.add_argument("file")
    fix.add_argument("--baseline", action="store_true", help="use the single-agent baseline")
    fix.add_argument("--improved", action="store_true", help="use the improved multi-agent design")
    fix.add_argument("--out", help="write the repaired code to this path")
    add_llm_args(fix)
    fix.set_defaults(func=cmd_fix)

    exp = sub.add_parser("experiment", help="run all systems on the benchmark")
    exp.add_argument("--suite", default="minibugs")
    exp.add_argument("--repeats", type=int, default=1, help="repeat runs (LLM output varies; use 3+ for real results)")
    exp.add_argument("--workers", type=int, default=4, help="parallel runs")
    exp.add_argument("--limit", type=int, help="only the first N bugs")
    exp.add_argument("--bugs", help="comma-separated bug names")
    exp.add_argument("--ablation", action="store_true", help="also run the ablation variants")
    exp.add_argument("--systems", help="only these systems: traditional,single,multi,improved (default: all)")
    exp.add_argument("--price-in", type=float, default=0.0, help="$ per 1M input tokens (from your provider's price list)")
    exp.add_argument("--price-out", type=float, default=0.0, help="$ per 1M output tokens")
    exp.add_argument("--out", default=str(ROOT / "results"))
    add_llm_args(exp)
    exp.set_defaults(func=cmd_experiment)

    srv = sub.add_parser("serve", help="start the FastAPI backend")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8000)
    srv.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    if not args.cmd:  # plain `python main.py`
        args = parser.parse_args(["experiment", "--ablation"])
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, ExperimentAborted) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
