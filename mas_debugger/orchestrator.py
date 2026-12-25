"""Orchestration layer (LangGraph) plus the baselines the experiments compare against.

Multi-agent graph:

    START -> analyze -> generate_tests -> run_tests -+-> (no bug / cannot run) -> END
                                                     |
                                                     +-> diagnose -> repair -> verify -+-> fixed / give up -> END
                                                            ^                          |
                                                            +------ not fixed --------+

Systems compared in the experiments
    Traditional   AST analysis + generated tests, reports failures, never repairs  (proposal: Baseline A)
    Single-agent  one prompt, one reply, patch applied without running anything    (proposal: Baseline B)
    Multi-agent   the graph above                                                  (proposed system)
and ablations of the multi-agent system (see ABLATIONS) to show which agent matters.
"""
from __future__ import annotations

import difflib
import time
from dataclasses import dataclass, field, replace
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from .agents import (AnalysisReport, BugDiagnosisAgent, CodeAnalysisAgent, Diagnosis, GeneratedTests,
                     Patch, RepairAgent, RepairContext, TestGenerationAgent, VerificationAgent)
from .llm import LLM, Usage
from .llm_agents import (LLMBugDiagnosisAgent, LLMRepairAgent, LLMTestGenerationAgent, OneShotRepairAgent,
                         extract_code_block, numbered)
from .sandbox import RunReport, run_tests


@dataclass
class Event:
    agent: str
    message: str


@dataclass
class PipelineConfig:
    max_attempts: int = 5          # repair-loop budget
    use_analysis: bool = True      # give agents the static-analysis hints
    llm_tests: bool = True         # LLM writes extra tests (otherwise docstring-example tests only)
    use_diagnosis: bool = True     # run the Diagnosis agent before repairing
    feedback: bool = True          # tell the Repair agent which earlier patches failed
    template_fallback: bool = False  # use template patches if the LLM reply is unusable
    rule_edge_tests: bool = True   # rule-based mode: also generate "must not raise" edge tests
    # --- "improved" multi-agent design (answers failures seen in the first experiment) ---
    single_shot_first: bool = False  # try one direct LLM fix first (verified), then fall back to the loop
    trust_spec: bool = False         # docstring tests are authoritative; stop when only LLM-written tests still fail
    patience: int = 2                # rejected attempts in a row before trust_spec stops the loop
    keep_docstrings: bool = False    # tell the LLM not to touch docstrings/comments


IMPROVED = dict(single_shot_first=True, trust_spec=True, keep_docstrings=True)


ABLATIONS: dict[str, dict] = {
    "full": {},
    "no_analysis": {"use_analysis": False},
    "no_extra_tests": {"llm_tests": False, "rule_edge_tests": False},
    "no_diagnosis": {"use_diagnosis": False},
    "no_feedback": {"feedback": False},
    "no_repair_loop": {"max_attempts": 1},
}


@dataclass
class PipelineResult:
    system: str
    success: bool | None           # the system's own verdict (None = it never checked its work)
    bug_detected: bool | None
    attempts: int
    original_code: str
    final_code: str
    events: list[Event]
    duration: float
    tests_generated: int = 0
    test_code: str = ""
    usage: Usage = field(default_factory=Usage)
    outcome: str = ""

    @property
    def diff(self) -> str:
        return "".join(difflib.unified_diff(
            self.original_code.splitlines(True), self.final_code.splitlines(True),
            "original.py", "repaired.py", n=2))


@dataclass
class Agents:
    analysis: CodeAnalysisAgent
    testgen: TestGenerationAgent
    diagnosis: BugDiagnosisAgent
    repair: RepairAgent
    verification: VerificationAgent
    oneshot: OneShotRepairAgent | None = None


def build_agents(llm: LLM | None, cfg: PipelineConfig) -> Agents:
    if llm is None:  # offline: deterministic rule-based agents
        return Agents(CodeAnalysisAgent(), TestGenerationAgent(edge=cfg.rule_edge_tests),
                      BugDiagnosisAgent(), RepairAgent(), VerificationAgent())
    return Agents(
        CodeAnalysisAgent(),
        LLMTestGenerationAgent(llm) if cfg.llm_tests else TestGenerationAgent(edge=False),
        LLMBugDiagnosisAgent(llm) if cfg.use_diagnosis else BugDiagnosisAgent(),
        LLMRepairAgent(llm, fallback=cfg.template_fallback, keep_docstrings=cfg.keep_docstrings),
        VerificationAgent(),
        OneShotRepairAgent(llm, cfg.keep_docstrings) if cfg.single_shot_first else None)


def _strip_hints(a: AnalysisReport) -> AnalysisReport:
    """Ablation 'no_analysis': hide the suspicious-line hints from downstream agents."""
    return replace(a, functions=[replace(f, suspicious=[]) for f in a.functions])


class State(TypedDict, total=False):
    module: str
    current: str
    analysis: AnalysisReport
    tests: GeneratedTests
    report: RunReport
    diagnosis: Diagnosis
    patch: Patch | None
    attempt: int
    tried: list
    history: list
    outcome: str
    stall: int


class MultiAgentPipeline:
    system = "Multi-agent"

    def __init__(self, llm: LLM | None = None, config: PipelineConfig | None = None, label: str | None = None):
        self.llm = llm
        self.cfg = config or PipelineConfig()
        self.agents = build_agents(llm, self.cfg)
        if label:
            self.system = label

    # ------------------------------------------------------------------
    def run(self, code: str, module: str, on_event: Callable[[Event], None] | None = None) -> PipelineResult:
        start = time.perf_counter()
        usage0 = self.llm.usage.snapshot() if self.llm else Usage()
        events: list[Event] = []
        cfg, ag = self.cfg, self.agents

        def emit(agent: str, message: str) -> None:
            ev = Event(agent, message)
            events.append(ev)
            if on_event:
                on_event(ev)

        def analyse(src: str) -> AnalysisReport:
            a = ag.analysis.run(src, module)
            return a if cfg.use_analysis else _strip_hints(a)

        # ---- nodes ------------------------------------------------------
        def n_analyze(s: State) -> State:
            a = analyse(s["current"])
            emit(ag.analysis.name, a.summary())
            return {"analysis": a}

        def n_generate(s: State) -> State:
            t = ag.testgen.run(s["analysis"])
            extra = f" + {t.llm} LLM-written test(s)" if t.llm else (f" + {t.edge} edge-case test(s)" if t.edge else "")
            emit(ag.testgen.name, f"{t.spec} spec test(s) from docstring examples{extra}")
            return {"tests": t}

        def n_run(s: State) -> State:
            r = run_tests(module, s["current"], s["tests"].code)
            emit("Test Runner", r.summary())
            if not r.cases or (r.error and not r.failed):
                emit("Orchestrator", "the generated tests did not run (or no test was produced); stopping")
                return {"report": r, "outcome": "error"}
            if r.ok:
                emit("Orchestrator", "all tests pass - no bug detected")
                return {"report": r, "outcome": "no_bug"}
            emit("Orchestrator", f"bug detected: {len(r.failed)} failing test(s): "
                                 + ", ".join(c.name for c in r.failed[:6]))
            return {"report": r, "outcome": "running", "attempt": 0, "tried": [s["current"]], "history": [], "stall": 0}

        def n_oneshot(s: State) -> State:
            patch = ag.oneshot.propose(s["current"])
            if patch is None:
                emit(ag.oneshot.name, "no usable direct fix; continuing with diagnosis and repair loop")
                return {"attempt": 1, "history": s["history"] + [("one-shot fix", "", "no valid code returned")], "stall": 1}
            emit(ag.oneshot.name, patch.description)
            v = ag.verification.verify(module, s["report"], patch, s["tests"].code)
            emit(ag.verification.name, v.summary())
            hist = s["history"] + [(patch.description, patch.diff, v.summary())]
            tried = s["tried"] + [patch.new_code]
            if v.accepted:
                if v.all_passed:
                    emit("Orchestrator", "fixed by the one-shot patch after verification")
                    return {"current": patch.new_code, "report": v.report, "history": hist, "tried": tried,
                            "attempt": 1, "outcome": "fixed", "stall": 0}
                return {"current": patch.new_code, "report": v.report, "history": hist, "tried": tried,
                        "attempt": 1, "stall": 0}
            emit("Orchestrator", "one-shot patch rejected and reverted; starting the diagnosis loop")
            return {"history": hist, "tried": tried, "attempt": 1, "stall": 1}

        def n_diagnose(s: State) -> State:
            a = analyse(s["current"])
            if cfg.use_diagnosis:
                d = ag.diagnosis.run(s["current"], a, s["report"])
            else:  # ablation: no diagnosis, the repair agent only sees the failing tests
                d = Diagnosis(None, None, "", "unknown", "", "", "", [], "")
                fn = a.functions[0] if a.functions else None
                lines = [x.line for f in a.functions for x in f.suspicious]
                if fn:
                    lines += list(range(max(fn.body_start, fn.start + 1), fn.end + 1))
                d.function, d.focus_lines = (fn.name if fn else None), list(dict.fromkeys(lines))
            if cfg.use_diagnosis:
                emit(ag.diagnosis.name, d.summary())
            return {"analysis": a, "diagnosis": d}

        def n_repair(s: State) -> State:
            attempt = s["attempt"] + 1
            ctx = RepairContext(s["report"].failed, list(s["history"]) if cfg.feedback else [])
            patch = ag.repair.propose(s["current"], s["analysis"], s["diagnosis"], set(s["tried"]), ctx)
            if patch is None:
                emit(ag.repair.name, "no untried candidate patches left; giving up")
                return {"patch": None, "attempt": attempt - 1, "outcome": "gave_up"}
            emit(ag.repair.name, f"attempt {attempt}: {patch.description}")
            return {"patch": patch, "attempt": attempt, "tried": s["tried"] + [patch.new_code]}

        def n_verify(s: State) -> State:
            patch: Patch = s["patch"]
            if patch.new_code == s["current"]:  # unusable LLM reply: nothing to run
                emit(ag.verification.name, "REJECTED - no valid change was produced")
                return {"history": s["history"] + [(patch.description, "", "no valid code returned")],
                        "stall": s.get("stall", 0) + 1, **spec_stop(s, s["current"], s["report"], s.get("stall", 0) + 1)}
            v = ag.verification.verify(module, s["report"], patch, s["tests"].code)
            emit(ag.verification.name, v.summary())
            hist = s["history"] + [(patch.description, patch.diff, v.summary())]
            if v.accepted:
                out = "fixed" if v.all_passed else "running"
                if out == "fixed":
                    emit("Orchestrator", f"fixed after {s['attempt']} attempt(s)")
                return {"current": patch.new_code, "report": v.report, "history": hist, "outcome": out, "stall": 0}
            emit("Orchestrator", "patch rejected and reverted")
            stall = s.get("stall", 0) + 1
            return {"history": hist, "stall": stall, **spec_stop(s, s["current"], s["report"], stall)}

        def spec_stop(s: State, current: str, report: RunReport, stall: int) -> State:
            """trust_spec: the docstring tests pass, only LLM-written tests still fail and nothing improves."""
            spec = [c for c in report.cases if c.name.startswith("test_spec_")]
            if (cfg.trust_spec and stall >= cfg.patience and current != s["tried"][0] and spec
                    and all(c.passed for c in spec)):
                left = len(report.failed)
                emit("Orchestrator", f"all docstring (spec) tests pass; only {left} LLM-written test(s) still fail "
                                     f"and {stall} attempts brought no progress: keeping the best patch (low confidence)")
                return {"outcome": "fixed_low_confidence"}
            return {}

        # ---- edges ------------------------------------------------------
        def after_run(s: State) -> str:
            if s["outcome"] != "running":
                return END
            return "oneshot" if ag.oneshot is not None else "diagnose"

        def after_oneshot(s: State) -> str:
            return END if s["outcome"] == "fixed" else "diagnose"

        def after_verify(s: State) -> str:
            if s["outcome"] in ("fixed", "fixed_low_confidence"):
                return END
            if s["attempt"] >= cfg.max_attempts:
                emit("Orchestrator", f"attempt limit ({cfg.max_attempts}) reached without a full fix")
                return END
            return "diagnose"

        def after_repair(s: State) -> str:
            return END if s["outcome"] == "gave_up" else "verify"

        g = StateGraph(State)
        for name, fn in [("analyze", n_analyze), ("generate_tests", n_generate), ("run_tests", n_run),
                         ("diagnose", n_diagnose), ("repair", n_repair), ("verify", n_verify)]:
            g.add_node(name, fn)
        g.add_edge(START, "analyze")
        g.add_edge("analyze", "generate_tests")
        g.add_edge("generate_tests", "run_tests")
        if ag.oneshot is not None:
            g.add_node("oneshot", n_oneshot)
            g.add_conditional_edges("run_tests", after_run, {"oneshot": "oneshot", END: END})
            g.add_conditional_edges("oneshot", after_oneshot, {"diagnose": "diagnose", END: END})
        else:
            g.add_conditional_edges("run_tests", after_run, {"diagnose": "diagnose", END: END})
        g.add_edge("diagnose", "repair")
        g.add_conditional_edges("repair", after_repair, {"verify": "verify", END: END})
        g.add_conditional_edges("verify", after_verify, {"diagnose": "diagnose", END: END})
        self.graph = g.compile()

        final: State = self.graph.invoke({"module": module, "current": code, "outcome": "running"},
                                         {"recursion_limit": 10 + 4 * cfg.max_attempts})
        outcome = final.get("outcome", "error")
        usage = (self.llm.usage.minus(usage0) if self.llm else Usage())
        return PipelineResult(
            system=self.system,
            success=outcome in ("fixed", "fixed_low_confidence", "no_bug") if outcome != "error" else False,
            bug_detected=None if outcome == "error" else outcome != "no_bug",
            attempts=final.get("attempt", 0),
            original_code=code, final_code=final["current"], events=events,
            duration=time.perf_counter() - start,
            tests_generated=final["tests"].total if "tests" in final else 0,
            test_code=final["tests"].code if "tests" in final else "",
            usage=usage, outcome=outcome if outcome != "running" else "limit")


# --------------------------------------------------------------------------
# Baselines
# --------------------------------------------------------------------------
SINGLE_SYSTEM = """You are an expert Python programmer. The file you are given contains a bug.
Find it and fix it with the smallest possible change. Reply with the COMPLETE corrected file in ONE ```python code block."""


class SingleAgentBaseline:
    """One agent, one shot: reads the code, replies with a fix, never runs a single test.

    With an LLM this is the classic 'Code -> LLM -> Fix' pipeline. Without an LLM it is the
    first template patch that the rule-based Repair agent would try (no tests, no diagnosis).
    """
    system = "Single-agent"

    def __init__(self, llm: LLM | None = None):
        self.llm = llm
        self.analysis = CodeAnalysisAgent()
        self.repair = RepairAgent()

    def run(self, code: str, module: str, on_event: Callable[[Event], None] | None = None) -> PipelineResult:
        start = time.perf_counter()
        usage0 = self.llm.usage.snapshot() if self.llm else Usage()
        events: list[Event] = []

        def emit(message: str) -> None:
            ev = Event("Single Agent", message)
            events.append(ev)
            if on_event:
                on_event(ev)

        final = code
        if self.llm:
            reply = self.llm.complete(SINGLE_SYSTEM, f"Buggy file:\n{numbered(code)}", max_tokens=3000)
            new = extract_code_block(reply)
            ok = False
            if new:
                try:
                    compile(new, "patched.py", "exec")
                    ok = True
                except SyntaxError:
                    pass
            if ok:
                final = new
                emit("LLM returned a patch; applied without running any tests")
            else:
                emit("LLM reply contained no valid code; returning the code unchanged")
        else:
            analysis = self.analysis.run(code, module)
            focus = [s.line for f in analysis.functions for s in f.suspicious]
            fn = analysis.functions[0] if analysis.functions else None
            guess = Diagnosis(fn.name if fn else None, None, "", "unknown", "", "", "", focus)
            patch = self.repair.propose(code, analysis, guess, {code})
            if patch:
                final = patch.new_code
                emit(f"proposed {patch.description} (applied without running any tests)")
            else:
                emit("could not think of a patch; returning code unchanged")
        usage = self.llm.usage.minus(usage0) if self.llm else Usage()
        return PipelineResult(self.system, None, None, 1, code, final, events,
                              time.perf_counter() - start, usage=usage, outcome="unverified")


class TraditionalTestingBaseline:
    """Baseline A: automated testing only. Generates tests and reports failures; no repair."""
    system = "Traditional testing"

    def __init__(self, config: PipelineConfig | None = None):
        self.cfg = config or PipelineConfig()
        self.analysis = CodeAnalysisAgent()
        self.testgen = TestGenerationAgent(edge=self.cfg.rule_edge_tests)

    def run(self, code: str, module: str, on_event: Callable[[Event], None] | None = None) -> PipelineResult:
        start = time.perf_counter()
        events: list[Event] = []
        a = self.analysis.run(code, module)
        t = self.testgen.run(a)
        r = run_tests(module, code, t.code)
        events.append(Event("Test Runner", r.summary()))
        detected = None if (r.error and not r.cases) else bool(r.failed)
        if on_event:
            for e in events:
                on_event(e)
        return PipelineResult(self.system, None, detected, 0, code, code, events, time.perf_counter() - start,
                              t.total, t.code, outcome="detect_only")
