"""LLM-driven versions of the Test Generation, Diagnosis and Repair agents.

Each one subclasses its rule-based twin from agents.py, so they are drop-in
replacements and the rule-based logic remains as the fallback.

Design rules that keep the LLM honest:
  * Tests built from the docstring examples are always kept (they are the trusted spec);
    LLM-written tests are added on top.
  * The Diagnosis agent starts from the real traceback location, and the LLM may refine it.
  * The Repair agent gets the failing tests AND every earlier patch that was rejected by
    the Verification agent, so it does not repeat mistakes.
  * Nothing the LLM says is trusted: patches are only accepted after the tests have run.
"""
from __future__ import annotations

import ast
import difflib
import json
import re

from .agents import (AnalysisReport, BugDiagnosisAgent, Diagnosis, GeneratedTests, Patch,
                     RepairAgent, RepairContext, TestGenerationAgent, _CAUSES)
from .llm import LLM
from .sandbox import RunReport

# --------------------------------------------------------------------------
# parsing helpers (the only place where raw LLM text is handled)
# --------------------------------------------------------------------------
_FENCE = re.compile(r"```[ \t]*(?:python|py)?[ \t]*\r?\n(.*?)```", re.S | re.I)


def extract_code_block(text: str) -> str | None:
    """Return the longest fenced code block, or the whole reply if it already looks like code."""
    blocks = _FENCE.findall(text or "")
    if blocks:
        return max(blocks, key=len).strip("\n") + "\n"
    stripped = (text or "").strip()
    if stripped and re.match(r"(def |import |from |class |@)", stripped):
        return stripped + "\n"
    return None


def extract_json(text: str) -> dict | None:
    """Find the first balanced {...} object in the reply and parse it."""
    text = text or ""
    start = text.find("{")
    while start != -1:
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        data = json.loads(text[start:i + 1])
                        return data if isinstance(data, dict) else None
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return None


def numbered(code: str) -> str:
    return "\n".join(f"{i:3d}| {line}" for i, line in enumerate(code.splitlines(), 1))


def _failure_text(failures, limit: int = 6, tb_lines: int = 12) -> str:
    out = []
    for c in failures[:limit]:
        tb = "\n".join(c.traceback.strip().splitlines()[-tb_lines:])
        out.append(f"- {c.name}: {c.error_type}: {c.message}\n{tb}")
    if len(failures) > limit:
        out.append(f"... and {len(failures) - limit} more failing tests")
    return "\n".join(out)


def _top_level_defs(code: str) -> set[str]:
    try:
        return {n.name for n in ast.parse(code).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    except SyntaxError:
        return set()


# --------------------------------------------------------------------------
# Agent 2 - Test generation
# --------------------------------------------------------------------------
TESTGEN_SYSTEM = """You are a meticulous software test engineer. You write small, correct pytest tests.
Rules:
- Use only plain functions named test_*: no classes, fixtures, parametrize or decorators.
- Each test has no arguments and contains one or a few `assert` statements.
- Derive every expected value from the specification in the docstring/comments, never from what the code currently returns (the code may be buggy).
- Cover: normal cases, boundary values, empty/minimal inputs, duplicates, negative numbers where meaningful.
- Only assert behaviour the specification defines. If unsure of the right answer, leave the test out.
- Use pytest.approx for floats. Do not import the module under test; it is already imported with `from <module> import *`.
Reply with ONE ```python code block and nothing else."""


class LLMTestGenerationAgent(TestGenerationAgent):
    name = "Test Generation Agent (LLM)"

    def __init__(self, llm: LLM, max_tests: int = 12):
        super().__init__(edge=False)
        self.llm = llm
        self.max_tests = max_tests

    def run(self, analysis: AnalysisReport) -> GeneratedTests:
        base = super().run(analysis)  # trusted spec tests from docstring examples
        hints = []
        for fn in analysis.functions:
            hints.append(f"- {fn.name}({', '.join(fn.params)}); flagged lines: "
                         + (", ".join(f"{s.line} ({'/'.join(s.kinds)})" for s in fn.suspicious[:5]) or "none"))
        user = (f"Module under test: `{analysis.module}` (already imported with `from {analysis.module} import *`).\n"
                f"Source code:\n```python\n{analysis.code}\n```\n\n"
                f"Static analysis:\n" + "\n".join(hints) + "\n\n"
                f"Tests for the examples in the docstring already exist ({base.spec}). "
                f"Write up to {self.max_tests} NEW tests: boundary values, edge cases and further typical inputs, "
                f"each with the expected result taken from the specification.")
        reply = self.llm.complete(TESTGEN_SYSTEM, user, max_tokens=2500)
        imports, tests = self._extract_tests(extract_code_block(reply) or "", analysis.module)
        if not tests:
            return base
        code = base.code.rstrip("\n") + f"\nfrom {analysis.module} import *  # noqa\n" + "\n".join(imports) + "\n\n\n"
        code += "\n\n\n".join(tests) + "\n"
        return GeneratedTests(code, base.spec, 0, llm=len(tests))

    def _extract_tests(self, block: str, module: str) -> tuple[list[str], list[str]]:
        try:
            tree = ast.parse(block)
        except SyntaxError:
            return [], []
        imports, tests, seen = [], [], set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                imports.append(ast.get_source_segment(block, node) or "")
            elif isinstance(node, ast.ImportFrom) and node.module != module:
                imports.append(ast.get_source_segment(block, node) or "")
            elif isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
                if node.decorator_list or node.args.args:
                    continue  # fixtures / parametrize are not supported by the sandbox
                src = ast.get_source_segment(block, node)
                if not src:
                    continue
                name = node.name if node.name.startswith("test_llm_") else "test_llm_" + node.name[5:].lstrip("_")
                while name in seen:
                    name += "_x"
                seen.add(name)
                tests.append(re.sub(rf"^def {re.escape(node.name)}\b", f"def {name}", src, count=1))
            if len(tests) >= self.max_tests:
                break
        return [i for i in imports if i], tests


# --------------------------------------------------------------------------
# Agent 3 - Diagnosis
# --------------------------------------------------------------------------
DIAG_SYSTEM = """You are an expert debugger. Given source code, failing tests and their tracebacks, find the root cause.
Reply with ONE JSON object and nothing else:
{"function": "<function containing the bug>", "line": <1-based line number of the faulty line>,
 "bug_type": "<one of: wrong_output, index_error, type_error, division_by_zero, infinite_loop, runtime_error>",
 "root_cause": "<one or two sentences explaining WHY it fails>"}"""


class LLMBugDiagnosisAgent(BugDiagnosisAgent):
    name = "Bug Diagnosis Agent (LLM)"

    def __init__(self, llm: LLM):
        self.llm = llm

    def run(self, code: str, analysis: AnalysisReport, report: RunReport) -> Diagnosis:
        rule = super().run(code, analysis, report)  # traceback-based first guess
        flagged = ", ".join(f"{s.line} ({'/'.join(s.kinds)})"
                            for f in analysis.functions for s in f.suspicious[:5]) or "none"
        user = (f"Source code (line numbers added):\n{numbered(code)}\n\n"
                f"Failing tests:\n{_failure_text(report.failed)}\n\n"
                f"Static analysis flags these lines: {flagged}\n"
                f"A rule-based tool guesses: {rule.summary()}\n"
                f"Decide where the bug really is.")
        data = extract_json(self.llm.complete(DIAG_SYSTEM, user, max_tokens=600))
        if not data:
            return rule
        n_lines = len(code.splitlines())
        line = data.get("line")
        if isinstance(line, str) and line.strip().isdigit():
            line = int(line)
        if not (isinstance(line, int) and 1 <= line <= n_lines):
            line = rule.line
        fn = data.get("function") if analysis.get(data.get("function")) else rule.function
        bug_type = data.get("bug_type") if data.get("bug_type") in _CAUSES else rule.bug_type
        cause = str(data.get("root_cause") or rule.cause)[:400]
        focus = ([line] if line else []) + [ln for ln in rule.focus_lines if ln != line]
        text = code.splitlines()[line - 1].strip() if line else rule.line_text
        return Diagnosis(fn, line, text, bug_type, rule.error_type, rule.message,
                         rule.failing_test, focus, cause)


# --------------------------------------------------------------------------
# Agent 4 - Repair
# --------------------------------------------------------------------------
REPAIR_SYSTEM = """You are an expert Python program-repair engineer.
Fix the bug with the SMALLEST possible change: keep function names, signatures, structure and comments.
Do not rewrite working code and do not add features. Reply with the COMPLETE corrected file in ONE ```python code block,
then, after the block, one short sentence describing the change."""


KEEP_DOCS = " Do not modify, delete or reformat docstrings or comments."

ONESHOT_SYSTEM = """You are an expert Python programmer. The file you are given contains a bug.
Find it and fix it with the smallest possible change. Reply with the COMPLETE corrected file in ONE ```python code block."""


class OneShotRepairAgent:
    """Direct one-call fix (what the single-agent baseline does); its patch is VERIFIED before it is kept."""
    name = "One-shot Repair (LLM)"

    def __init__(self, llm: LLM, keep_docstrings: bool = False):
        self.llm = llm
        self.keep_docstrings = keep_docstrings

    def propose(self, code: str) -> Patch | None:
        system = ONESHOT_SYSTEM + (KEEP_DOCS if self.keep_docstrings else "")
        new = extract_code_block(self.llm.complete(system, f"Buggy file:\n{numbered(code)}", max_tokens=3000))
        if not new or new.strip() == code.strip():
            return None
        try:
            compile(new, "patched.py", "exec")
        except SyntaxError:
            return None
        if not _top_level_defs(code) <= _top_level_defs(new):
            return None
        diff = "".join(difflib.unified_diff(code.splitlines(True), new.splitlines(True), "before.py", "after.py", n=1))
        changed = sum(1 for ln in diff.splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---"))
        return Patch(f"one-shot LLM patch ({changed} changed lines)", new, diff)


class LLMRepairAgent(RepairAgent):
    name = "Repair Agent (LLM)"

    def __init__(self, llm: LLM, fallback: bool = False, keep_docstrings: bool = False):
        self.llm = llm
        self.fallback = fallback  # use the template patches when the LLM reply is unusable
        self.keep_docstrings = keep_docstrings

    def propose(self, code: str, analysis: AnalysisReport, diagnosis: Diagnosis,
                tried: set[str], context: RepairContext | None = None) -> Patch | None:
        parts = [f"Buggy file (line numbers added):\n{numbered(code)}"]
        if diagnosis.bug_type != "unknown" or diagnosis.cause:
            where = f"{diagnosis.function}(), line {diagnosis.line}" if diagnosis.line else f"{diagnosis.function}()"
            parts.append(f"Diagnosis: {diagnosis.bug_type} in {where}. {diagnosis.cause}")
        if context and context.failures:
            parts.append(f"Failing tests:\n{_failure_text(context.failures)}")
        if context and context.history:
            hist = []
            for i, (desc, diff, verdict) in enumerate(context.history, 1):
                hist.append(f"Attempt {i}: {desc}\n{diff.strip()}\nResult: {verdict}")
            parts.append("Earlier attempts that did NOT fully fix the bug (do not repeat them):\n" + "\n\n".join(hist))
        reply = self.llm.complete(REPAIR_SYSTEM + (KEEP_DOCS if self.keep_docstrings else ""), "\n\n".join(parts), max_tokens=3000)

        new = extract_code_block(reply)
        if new and new.strip() != code.strip() and new not in tried:
            try:
                compile(new, "patched.py", "exec")
            except SyntaxError:
                new = None
        else:
            new = None
        if new and not _top_level_defs(code) <= _top_level_defs(new):
            new = None  # the LLM dropped a function: unusable
        if new:
            diff = "".join(difflib.unified_diff(code.splitlines(True), new.splitlines(True),
                                                "before.py", "after.py", n=1))
            changed = sum(1 for ln in diff.splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---"))
            tail = re.sub(r"```.*?```", "", reply, flags=re.S).strip().splitlines()
            note = tail[-1][:160] if tail else "rewrite"
            return Patch(f"LLM patch ({changed} changed lines): {note}", new, diff)
        if self.fallback:
            return super().propose(code, analysis, diagnosis, tried, context)
        # An unusable reply still costs an attempt: return a no-op marker the orchestrator treats as a failed try.
        return Patch("LLM reply was unusable (no valid new code)", code, "")
