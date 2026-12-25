"""Experiment harness: run every system on every bug and collect the metrics from the proposal.

Success is judged by HELD-OUT reference tests that no agent ever sees.

Metrics (per system)
  repair success rate   fixed bugs / total bugs (held-out tests all pass)
  bug detection rate    bugs for which the system's own tests failed (systems that run tests)
  execution success     the final code compiles and the reference tests can run
  regression rate       runs where a previously passing reference test now fails
  false-claim rate      of the bugs the system reported as FIXED, how many the held-out tests reject
                        (an over-fitted patch: it passes the system's own, weaker tests)
  attempts              repair iterations needed (fixed bugs only)
  execution time        seconds per bug
  tokens / cost         LLM tokens per bug, and cost per successfully repaired bug (if prices are given)
"""
from __future__ import annotations

import csv
import json
import statistics
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .benchmark import Bug


class ExperimentAborted(RuntimeError):
    """Raised when most LLM runs crash (bad key, exhausted quota), so no misleading table is produced."""


@dataclass
class SystemSpec:
    label: str
    factory: Callable[[], object]   # builds a fresh system (and a fresh LLM client) for every run
    group: str = "main"             # "main" or "ablation"


def _changed_lines(diff: str) -> int:
    return sum(1 for ln in diff.splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---"))


def evaluate_one(bug: Bug, spec: SystemSpec, repeat: int, before_passed: set[str],
                 prices: tuple[float, float]) -> dict:
    system = spec.factory()
    try:
        res = system.run(bug.code, bug.module)
        err = ""
    except Exception as exc:  # an LLM outage etc. must not kill the whole experiment
        from .orchestrator import PipelineResult
        from .llm import Usage
        res = PipelineResult(spec.label, False, None, 0, bug.code, bug.code, [], 0.0, usage=Usage(), outcome="crashed")
        import traceback
        where = traceback.extract_tb(exc.__traceback__)[-1]
        err = f"{type(exc).__name__}: {exc} [{Path(where.filename).name}:{where.lineno}]"[:300]
    after = bug.oracle(res.final_code)
    exec_ok = after.compiled and not after.error
    repaired = after.ok
    lost = before_passed if not exec_ok else before_passed - after.passed_names
    return {
        "suite": bug.suite, "bug": bug.name, "kind": bug.kind, "system": spec.label, "group": spec.group,
        "repeat": repeat,
        "detected": res.bug_detected,
        "verified": res.success,
        "repaired": repaired,
        "false_claim": res.outcome in ("fixed", "fixed_low_confidence") and not repaired,   # claimed a fix that the held-out tests reject
        "exec_ok": exec_ok,
        "regressions": len(lost),
        "attempts": res.attempts,
        "time_s": round(res.duration, 2),
        "tests_generated": res.tests_generated,
        "patch_lines": _changed_lines(res.diff),
        "llm_calls": res.usage.calls,
        "tokens_in": res.usage.input_tokens,
        "tokens_out": res.usage.output_tokens,
        "cost": res.usage.cost(*prices),
        "outcome": res.outcome,
        "error": err,
    }


def run_experiment(bugs: list[Bug], specs: list[SystemSpec], repeats: int = 1, workers: int = 4,
                   prices: tuple[float, float] = (0.0, 0.0),
                   progress: Callable[[int, int, dict], None] | None = None) -> list[dict]:
    before = {b.name: b.oracle(b.code).passed_names for b in bugs}   # reference tests passing on the buggy code
    tasks = [(b, s, r) for r in range(1, repeats + 1) for b in bugs for s in specs]
    rows: list[dict] = []
    crashed = ok_llm = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [pool.submit(evaluate_one, b, s, r, before[b.name], prices) for b, s, r in tasks]
        for i, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            rows.append(row)
            if row["error"]:
                crashed += 1
            elif row["llm_calls"] > 0:
                ok_llm += 1
            if progress:
                progress(i, len(tasks), row)
            if crashed >= 6 and crashed > 2 * ok_llm:  # the LLM is not answering: stop, do not waste quota
                for f in futures:
                    f.cancel()
                raise ExperimentAborted(
                    f"{crashed} runs crashed and only {ok_llm} LLM runs succeeded. Last error: {row['error']}\n"
                    "Fix the cause (wrong key? quota exhausted? try --workers 1 or fewer bugs) and run again.")
    order = {s.label: i for i, s in enumerate(specs)}
    names = {b.name: i for i, b in enumerate(bugs)}
    rows.sort(key=lambda r: (r["repeat"], names[r["bug"]], order[r["system"]]))
    return rows


# --------------------------------------------------------------------------
# summaries
# --------------------------------------------------------------------------
def _pct(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None


def summarise(rows: list[dict]) -> list[dict]:
    out = []
    for label in dict.fromkeys(r["system"] for r in rows):
        rs = [r for r in rows if r["system"] == label]
        fixed = [r for r in rs if r["repaired"]]
        by_rep = defaultdict(list)
        for r in rs:
            by_rep[r["repeat"]].append(r["repaired"])
        rates = [100 * sum(v) / len(v) for v in by_rep.values()]
        det = [r for r in rs if r["detected"] is not None]
        claims = [r for r in rs if r["outcome"] in ("fixed", "fixed_low_confidence")]
        tokens = [r["tokens_in"] + r["tokens_out"] for r in rs]
        cost = sum(r["cost"] for r in rs)
        out.append({
            "system": label, "group": rs[0]["group"], "runs": len(rs), "bugs": len({r["bug"] for r in rs}),
            "repair_success_pct": round(statistics.mean(rates), 1),
            "repair_success_std": round(statistics.pstdev(rates), 1) if len(rates) > 1 else None,
            "detection_pct": _pct(sum(1 for r in det if r["detected"]), len(det)),
            "exec_success_pct": _pct(sum(r["exec_ok"] for r in rs), len(rs)),
            "regression_pct": _pct(sum(1 for r in rs if r["regressions"] > 0), len(rs)),
            "false_claim_pct": _pct(sum(r["false_claim"] for r in claims), len(claims)),
            "avg_attempts_fixed": round(statistics.mean(r["attempts"] for r in fixed), 2) if fixed else None,
            "avg_time_s": round(statistics.mean(r["time_s"] for r in rs), 2),
            "avg_tokens": round(statistics.mean(tokens)) if any(tokens) else 0,
            "cost_total": round(cost, 4),
            "cost_per_repair": round(cost / len(fixed), 4) if fixed and cost else None,
        })
    return out


def by_kind(rows: list[dict], systems: list[str]) -> dict[str, dict[str, str]]:
    table: dict[str, dict[str, str]] = {}
    for kind in sorted({r["kind"] for r in rows if r["kind"]}):
        table[kind] = {}
        for s in systems:
            rs = [r for r in rows if r["kind"] == kind and r["system"] == s]
            table[kind][s] = f"{sum(r['repaired'] for r in rs)}/{len(rs)}" if rs else "-"
    return table


def _fmt(v, suffix="") -> str:
    return "-" if v is None else f"{v}{suffix}"


def to_markdown(rows: list[dict], summary: list[dict], meta: dict) -> str:
    main = [s for s in summary if s["group"] == "main"]
    abl = [s for s in summary if s["group"] == "ablation"]
    md = ["# Experiment results", "",
          f"- Suite: **{meta.get('suite')}** ({summary[0]['bugs']} bugs), repeats: {meta.get('repeats')}",
          f"- Agents: **{meta.get('backend')}**", f"- Date: {meta.get('date')}",
          "- Success = all held-out reference tests pass; the agents never see these tests.", ""]
    if meta.get("backend", "").startswith("offline"):
        md += ["> **Offline run:** the agents are the deterministic rule-based versions (AST analysis + patch templates), "
               "not an LLM. These numbers show the architecture and the verification loop, not LLM performance.", ""]

    def table(items, with_cost):
        head = ["System", "Repair success", "Detection", "Exec. success", "Regression rate", "False 'fixed' claims",
                "Avg attempts (fixed)", "Avg time (s)"]
        if with_cost:
            head += ["Tokens / bug", "Cost / repaired bug"]
        out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for s in items:
            rs = _fmt(s["repair_success_pct"], "%") + (f" ± {s['repair_success_std']}" if s["repair_success_std"] is not None else "")
            cells = [s["system"], rs, _fmt(s["detection_pct"], "%"), _fmt(s["exec_success_pct"], "%"),
                     _fmt(s["regression_pct"], "%"), _fmt(s["false_claim_pct"], "%"),
                     _fmt(s["avg_attempts_fixed"]), str(s["avg_time_s"])]
            if with_cost:
                cells += [str(s["avg_tokens"]), _fmt(s["cost_per_repair"])]
            out.append("| " + " | ".join(cells) + " |")
        return out

    with_cost = any(s["avg_tokens"] for s in summary)
    md += ["## Main comparison", ""] + table(main, with_cost)
    if abl:
        md += ["", "## Ablation study (multi-agent system with one component removed)", ""] + table(abl, with_cost)
    systems = [s["system"] for s in summary]
    kinds = by_kind(rows, systems)
    md += ["", "## Repairs by bug type (fixed / runs)", "", "| Bug type | " + " | ".join(systems) + " |",
           "|---|" + "---|" * len(systems)]
    for kind, cells in kinds.items():
        md.append(f"| {kind} | " + " | ".join(cells[s] for s in systems) + " |")
    md += ["", "## Per bug (fixed / runs)", "", "| Bug | Type | " + " | ".join(systems) + " |",
           "|---|---|" + "---|" * len(systems)]
    for bug in dict.fromkeys(r["bug"] for r in rows):
        kind = next(r["kind"] for r in rows if r["bug"] == bug)
        cells = []
        for s in systems:
            rs = [r for r in rows if r["bug"] == bug and r["system"] == s]
            cells.append(f"{sum(r['repaired'] for r in rs)}/{len(rs)}")
        md.append(f"| {bug} | {kind} | " + " | ".join(cells) + " |")
    crashed = [r for r in rows if r["error"]]
    if crashed:
        md += ["", f"**{len(crashed)} run(s) crashed** (e.g. API errors), first: `{crashed[0]['error']}`"]
    return "\n".join(md) + "\n"


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------
def make_charts(rows: list[dict], summary: list[dict], out_dir: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    paths = []
    colors = {"main": "#3b6ea8", "ablation": "#8a9bb0"}

    def bars(items, title, name):
        if not items:
            return
        fig, ax = plt.subplots(figsize=(max(5.5, 1.3 * len(items) + 2), 4))
        xs = range(len(items))
        vals = [s["repair_success_pct"] for s in items]
        errs = [s["repair_success_std"] or 0 for s in items]
        ax.bar(xs, vals, yerr=errs if any(errs) else None, color=[colors[s["group"]] for s in items], capsize=3)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9)
        ax.set_xticks(list(xs))
        ax.set_xticklabels([s["system"].replace(": ", "\n") for s in items], fontsize=8)
        ax.set_ylim(0, 108)
        ax.set_ylabel("Bugs repaired (held-out tests)")
        ax.set_title(title)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        p = out_dir / name
        fig.savefig(p, dpi=160)
        plt.close(fig)
        paths.append(p)

    bars([s for s in summary if s["group"] == "main"], "Repair success rate by system", "repair_success.png")
    abl = [s for s in summary if s["group"] in ("main", "ablation") and (s["group"] == "ablation" or s["system"] == "Multi-agent")]
    if len(abl) > 1:
        bars(abl, "Ablation: removing one component of the multi-agent system", "ablation.png")

    # per-bug heat map
    systems = [s["system"] for s in summary]
    bugs = list(dict.fromkeys(r["bug"] for r in rows))
    grid = [[(lambda rs: sum(r["repaired"] for r in rs) / len(rs) if rs else 0)(
        [r for r in rows if r["bug"] == b and r["system"] == s]) for s in systems] for b in bugs]
    fig, ax = plt.subplots(figsize=(max(5, 1.0 * len(systems) + 3), max(4, 0.28 * len(bugs) + 1)))
    ax.imshow(grid, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(systems)))
    ax.set_xticklabels([s.replace(": ", "\n") for s in systems], fontsize=7)
    ax.set_yticks(range(len(bugs)))
    ax.set_yticklabels(bugs, fontsize=7)
    ax.set_title("Which bug each system repaired (dark = fixed)")
    fig.tight_layout()
    p = out_dir / "per_bug.png"
    fig.savefig(p, dpi=160)
    plt.close(fig)
    paths.append(p)
    return paths


def save(rows: list[dict], summary: list[dict], meta: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=2),
                                          encoding="utf-8")
    with open(out_dir / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out_dir / "RESULTS.md").write_text(to_markdown(rows, summary, meta), encoding="utf-8")
    try:
        make_charts(rows, summary, out_dir)
    except Exception as exc:  # charts are a bonus; never lose the numbers because of them
        print(f"(charts skipped: {exc})")


def console_table(summary: list[dict]) -> str:
    head = f"{'system':<34}{'repair':<14}{'detect':<9}{'regress':<9}{'false-claim':<13}{'attempts':<10}{'time(s)':<9}tokens"
    lines = [head, "-" * len(head)]
    for s in summary:
        rs = _fmt(s["repair_success_pct"], "%") + (f"±{s['repair_success_std']}" if s["repair_success_std"] is not None else "")
        lines.append(f"{s['system']:<34}{rs:<14}{_fmt(s['detection_pct'], '%'):<9}{_fmt(s['regression_pct'], '%'):<9}"
                     f"{_fmt(s['false_claim_pct'], '%'):<13}{_fmt(s['avg_attempts_fixed']):<10}{s['avg_time_s']:<9}{s['avg_tokens']}")
    return "\n".join(lines)


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")
