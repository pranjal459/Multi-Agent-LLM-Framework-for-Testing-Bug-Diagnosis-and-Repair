
from __future__ import annotations

import ast
import difflib
import doctest
import re
from dataclasses import dataclass, field

from . import mutations
from .sandbox import RunReport, run_tests


# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------
def _call_of(source: str, fname: str) -> ast.Call | None:
   
    try:
        node = ast.parse(source, mode="eval").body
    except SyntaxError:
        return None
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "print" and len(node.args) == 1):
        node = node.args[0]
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == fname and not node.keywords):
        return node
    return None


def _literal(node: ast.AST):
    try:
        return True, ast.literal_eval(node)
    except (ValueError, SyntaxError):
        return False, None


# --------------------------------------------------------------------------
# Agent 1 - Code Analysis
# --------------------------------------------------------------------------
@dataclass
class Suspicious:
    line: int
    kinds: list[str]
    weight: int
    text: str


@dataclass
class FunctionInfo:
    name: str
    params: list[str]
    start: int
    end: int
    body_start: int
    indent: str
    examples: list[tuple[str, str]]
    param_kinds: dict[str, str]
    suspicious: list[Suspicious]
    calls: list[str]


@dataclass
class AnalysisReport:
    module: str
    functions: list[FunctionInfo]
    imports: list[str]
    n_lines: int
    code: str = ""

    def get(self, name: str | None) -> FunctionInfo | None:
        return next((f for f in self.functions if f.name == name), None)

    def function_at(self, line: int) -> FunctionInfo | None:
        return next((f for f in self.functions if f.start <= line <= f.end), None)

    def summary(self) -> str:
        n_susp = sum(len(f.suspicious) for f in self.functions)
        names = ", ".join(f.name + "()" for f in self.functions) or "none"
        return f"{self.n_lines} lines, functions: {names}; {n_susp} suspicious line(s) flagged"


class CodeAnalysisAgent:
    name = "Code Analysis Agent"

    def run(self, code: str, module: str) -> AnalysisReport:
        tree = ast.parse(code)
        src = code.splitlines()
        imports = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                imports += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")
        module_examples: list[tuple[str, str]] = []  # examples in module-level strings (e.g. QuixBugs style)
        for node in tree.body:
            if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)):
                module_examples += self._examples(node.value.value)
        funcs = [self._function(n, src, module_examples) for n in tree.body if isinstance(n, ast.FunctionDef)]
        return AnalysisReport(module, funcs, imports, len(src), code)

    @staticmethod
    def _examples(text: str) -> list[tuple[str, str]]:
        try:
            return [(e.source.strip(), e.want.strip()) for e in doctest.DocTestParser().get_examples(text)]
        except ValueError:
            return []

    def _function(self, node: ast.FunctionDef, src: list[str],
                  module_examples: list[tuple[str, str]] = ()) -> FunctionInfo:
        doc = ast.get_docstring(node) or ""
        examples = self._examples(doc)
        for ex in module_examples:
            if ex not in examples and _call_of(ex[0], node.name) is not None:
                examples.append(ex)
        params = [a.arg for a in node.args.args]

        stmts = node.body
        has_doc = (isinstance(stmts[0], ast.Expr) and isinstance(stmts[0].value, ast.Constant)
                   and isinstance(stmts[0].value.value, str))
        first = stmts[1] if has_doc and len(stmts) > 1 else stmts[0]
        one_liner = first.lineno == node.lineno
        body_start = -1 if (one_liner or (has_doc and len(stmts) == 1)) else first.lineno
        indent = " " * first.col_offset

        kinds: dict[str, str] = {}
        for source, _ in examples:
            call = _call_of(source, node.name)
            if call is None:
                continue
            for p, arg in zip(params, call.args):
                ok, value = _literal(arg)
                if ok:
                    kinds.setdefault(p, "sequence" if isinstance(value, (list, tuple, str, dict, set)) else "scalar")

        marks: dict[int, Suspicious] = {}

        def mark(n: ast.AST, kind: str, weight: int) -> None:
            s = marks.setdefault(n.lineno, Suspicious(n.lineno, [], 0, src[n.lineno - 1].strip()))
            if kind not in s.kinds:
                s.kinds.append(kind)
            s.weight = max(s.weight, weight)

        calls: list[str] = []
        for n in ast.walk(node):
            if isinstance(n, ast.BinOp):
                if isinstance(n.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                    mark(n, "division", 5)
                elif isinstance(n.op, (ast.Add, ast.Sub, ast.Mult)):
                    mark(n, "arithmetic", 2)
            elif isinstance(n, ast.Compare) and any(isinstance(o, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for o in n.ops):
                mark(n, "boundary-comparison", 4)
            elif isinstance(n, ast.Call):
                if isinstance(n.func, ast.Name):
                    calls.append(n.func.id)
                    if n.func.id == "range":
                        mark(n, "loop-bound", 4)
            elif isinstance(n, ast.Subscript):
                mark(n, "indexing", 3)
        suspicious = sorted(marks.values(), key=lambda s: (-s.weight, s.line))
        return FunctionInfo(node.name, params, node.lineno, node.end_lineno or node.lineno,
                            body_start, indent, examples, kinds, suspicious, sorted(set(calls)))


# --------------------------------------------------------------------------
# Agent 2 - Test Generation
# --------------------------------------------------------------------------
@dataclass
class GeneratedTests:
    code: str
    spec: int
    edge: int
    llm: int = 0

    @property
    def total(self) -> int:
        return self.spec + self.edge + self.llm


def _variants(node: ast.AST) -> list:
    ok, v = _literal(node)
    if not ok or isinstance(v, bool):
        return []
    if isinstance(v, (int, float)):
        out = [0, -1, 1]
    elif isinstance(v, list):
        out = [[]] + ([[v[0]]] if v else [])
    elif isinstance(v, tuple):
        out = [()]
    elif isinstance(v, str):
        out = ["", " "]
    elif isinstance(v, dict):
        out = [{}]
    else:
        return []
    return [x for x in out if x != v]


class TestGenerationAgent:
    name = "Test Generation Agent"
    __test__ = False  # not a pytest class

    def __init__(self, edge: bool = True):
        self.edge = edge  # also generate "must not raise" tests for boundary inputs

    def run(self, analysis: AnalysisReport) -> GeneratedTests:
        names = [f.name for f in analysis.functions]
        lines = ["import pytest", f"from {analysis.module} import {', '.join(names)}", "", ""]
        seen: set[str] = set()
        n_spec = n_edge = 0

        for fn in analysis.functions:
            base: ast.Call | None = None
            k = 0
            for source, want in fn.examples:
                call = _call_of(source, fn.name)
                if call is None:
                    continue
                if base is None:
                    base = call
                ok, expected = _literal(ast.parse(want, mode="eval").body) if want else (False, None)
                text = ast.unparse(call)
                if not ok or text in seen:
                    continue
                seen.add(text)
                k += 1
                n_spec += 1
                if expected is None:
                    check = f"assert {text} is None"
                elif isinstance(expected, float):
                    check = f"assert {text} == pytest.approx({expected!r})"
                else:
                    check = f"assert {text} == {expected!r}"
                lines += [f"def test_spec_{fn.name}_{k}():", f"    {check}", "", ""]

            if base is None or not self.edge:
                continue
            e = 0
            for idx, arg in enumerate(base.args):
                for variant in _variants(arg):
                    args = [ast.unparse(a) for a in base.args]
                    args[idx] = repr(variant)
                    text = f"{fn.name}({', '.join(args)})"
                    if text in seen:
                        continue
                    seen.add(text)
                    e += 1
                    n_edge += 1
                    lines += [f"def test_edge_{fn.name}_{e}():",
                              f"    {text}  # edge case: must not raise", "", ""]
        return GeneratedTests("\n".join(lines), n_spec, n_edge)


# --------------------------------------------------------------------------
# Agent 3 - Bug Diagnosis
# --------------------------------------------------------------------------
@dataclass
class Diagnosis:
    function: str | None
    line: int | None
    line_text: str
    bug_type: str
    error_type: str
    message: str
    failing_test: str
    focus_lines: list[int] = field(default_factory=list)
    cause: str = ""

    def summary(self) -> str:
        where = f"{self.function}() line {self.line}" if self.line else f"{self.function}()"
        return f"{self.bug_type} in {where}: `{self.line_text}`. {self.cause}"


_BUG_TYPES = {
    "Timeout": "infinite_loop",
    "RecursionError": "infinite_loop",
    "ZeroDivisionError": "division_by_zero",
    "IndexError": "index_error",
    "KeyError": "index_error",
    "TypeError": "type_error",
    "AttributeError": "type_error",
    "AssertionError": "wrong_output",
}
_CAUSES = {
    "infinite_loop": "The code never terminates (or recurses forever): a loop/recursion condition, bound or step is wrong.",
    "division_by_zero": "The divisor can be zero for an edge-case input and nothing guards it.",
    "index_error": "An index falls outside the valid range (off-by-one or empty input).",
    "type_error": "A value has an unexpected type (for example None or an empty container).",
    "wrong_output": "The function returns a wrong value; likely a boundary, loop-bound or operator mistake on a flagged line.",
    "runtime_error": "The function raised an unexpected exception.",
}


class BugDiagnosisAgent:
    name = "Bug Diagnosis Agent"

    def run(self, code: str, analysis: AnalysisReport, report: RunReport) -> Diagnosis:
        src = code.splitlines()

        def frame(case) -> int | None:
            hits = re.findall(rf"^{re.escape(analysis.module)}\.py:(\d+):", case.traceback, re.M)
            if not hits:  # timeouts report their location inside the message
                hits = re.findall(rf"{re.escape(analysis.module)}\.py:(\d+)", case.message)
            return int(hits[-1]) if hits else None

        failures = report.failed
        if not failures:  # nothing to diagnose (e.g. the test run produced no results)
            return Diagnosis(None, None, "", "runtime_error", "", "", "", [], "There is no failing test to diagnose.")
        primary = next((c for c in failures if frame(c)), failures[0])
        line = frame(primary)
        fn = analysis.function_at(line) if line else None
        if fn is None:
            m = re.match(r"test_(?:spec|edge)_(.+)_\d+$", primary.name)
            fn = analysis.get(m.group(1)) if m else None

        focus: list[int] = []
        if line:
            focus.append(line)
        if fn:
            focus += [s.line for s in fn.suspicious if s.line not in focus]
            for ln in range(max(fn.body_start, fn.start + 1), fn.end + 1):
                text = src[ln - 1].strip()
                if ln not in focus and text and not text.startswith("#"):
                    focus.append(ln)

        bug_type = _BUG_TYPES.get(primary.error_type, "runtime_error")
        shown = line or (focus[0] if focus else None)
        line_text = src[shown - 1].strip() if shown else ""
        cause = _CAUSES[bug_type]
        if bug_type == "wrong_output" and primary.message:
            cause += f" ({primary.message})"
        return Diagnosis(fn.name if fn else None, line if line else shown, line_text, bug_type,
                         primary.error_type, primary.message, primary.name, focus, cause)


# --------------------------------------------------------------------------
# Agent 4 - Repair
# --------------------------------------------------------------------------
@dataclass
class Patch:
    description: str
    new_code: str
    diff: str = ""


@dataclass
class RepairContext:
    """What the repair agent is told besides the code: current failures + what already failed."""
    failures: list = field(default_factory=list)            # CaseResult objects
    history: list[tuple[str, str, str]] = field(default_factory=list)  # (description, diff, verdict)


class RepairAgent:
    name = "Repair Agent"

    def propose(self, code: str, analysis: AnalysisReport, diagnosis: Diagnosis,
                tried: set[str], context: "RepairContext | None" = None) -> Patch | None:
        """Return the best candidate patch that has not been tried yet.

        `context` (failing tests + history of rejected patches) is used by the LLM repair agent;
        the template agent ignores it.
        """
        fn = analysis.get(diagnosis.function)
        for patch in self._candidates(code, fn, diagnosis):
            if patch.new_code == code or patch.new_code in tried:
                continue
            patch.diff = "".join(difflib.unified_diff(
                code.splitlines(True), patch.new_code.splitlines(True),
                "before.py", "after.py", n=1))
            return patch
        return None

    def _candidates(self, code: str, fn: FunctionInfo | None, diagnosis: Diagnosis):
        lines = code.splitlines()
        cats = mutations.PRIORITY.get(diagnosis.bug_type, mutations.PRIORITY["runtime_error"])
        guards_done = False
        for ln in diagnosis.focus_lines:
            if not 1 <= ln <= len(lines):
                continue
            for cat in cats:
                if cat == "param_guard":
                    if not guards_done and fn is not None:
                        guards_done = True
                        yield from self._guards(lines, fn)
                    continue
                for new_line, desc in mutations.for_line(cat, lines[ln - 1]):
                    new = lines.copy()
                    new[ln - 1] = new_line
                    yield Patch(f"line {ln}: {desc}", "\n".join(new) + "\n")

    @staticmethod
    def _guards(lines: list[str], fn: FunctionInfo):
        if fn.body_start <= 0:
            return
        for param in fn.params:
            if fn.param_kinds.get(param) != "sequence":
                continue
            for default in ("None", "0"):
                new = lines.copy()
                new.insert(fn.body_start - 1, f"{fn.indent}if not {param}: return {default}")
                yield Patch(f"insert guard `if not {param}: return {default}` at the top of {fn.name}()",
                            "\n".join(new) + "\n")


# --------------------------------------------------------------------------
# Agent 5 - Verification
# --------------------------------------------------------------------------
@dataclass
class Verdict:
    compiles: bool
    all_passed: bool
    failures_before: int
    failures_after: int
    regressions: list[str]
    accepted: bool
    report: RunReport

    def summary(self) -> str:
        if not self.compiles:
            return f"REJECTED - patch does not compile ({self.report.error})"
        parts = [f"failing tests {self.failures_before} -> {self.failures_after}"]
        if self.regressions:
            parts.append(f"regressions: {', '.join(self.regressions)}")
        verdict = "ALL TESTS PASS" if self.all_passed else ("ACCEPTED (progress)" if self.accepted else "REJECTED (no progress)")
        return f"{verdict} - " + "; ".join(parts)


class VerificationAgent:
    """Never asks an LLM whether a fix 'looks right' - it executes it."""
    name = "Verification Agent"

    def verify(self, module: str, base: RunReport, patch: Patch, test_code: str) -> Verdict:
        report = run_tests(module, patch.new_code, test_code)  # compile check + full re-run
        if not report.compiled or report.error:
            return Verdict(report.compiled, False, len(base.failed), len(base.failed), [], False, report)
        regressions = sorted(base.passed_names - report.passed_names)  # regression check
        before, after = len(base.failed), len(report.failed)
        accepted = bool(report.cases) and not regressions and (report.ok or after < before)
        return Verdict(True, report.ok, before, after, regressions, accepted, report)
