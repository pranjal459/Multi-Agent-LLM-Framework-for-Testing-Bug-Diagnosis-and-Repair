"""Sandboxed test execution.

Code and tests are written to a throw-away directory and pytest is run in a
subprocess, so a buggy program can never take down the framework itself.

Every test runs in a worker thread with a time limit (a tiny pytest plugin is
written next to the tests). An infinite loop therefore shows up as an ordinary
failed test ("Timeout ... at module.py:LINE") instead of hanging the whole run,
and it works on Windows as well as Linux/macOS.

NOTE: this isolates crashes and hangs, not malicious code. Run the framework
inside Docker (see Dockerfile) if you ever execute untrusted programs.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

_CONFTEST = '''
import os, sys, threading
import pytest

TIMEOUT = float(os.environ.get("MAS_TEST_TIMEOUT", "2"))
MODULE_FILE = {module_file!r}
_leaked = []


@pytest.hookimpl(tryfirst=True)
def pytest_pyfunc_call(pyfuncitem):
    names = pyfuncitem._fixtureinfo.argnames
    kwargs = {{n: pyfuncitem.funcargs[n] for n in names}}
    box = {{}}

    def target():
        try:
            pyfuncitem.obj(**kwargs)
        except BaseException as exc:
            box["exc"] = exc

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(TIMEOUT)
    if t.is_alive():
        _leaked.append(t)
        where = ""
        frame = sys._current_frames().get(t.ident)
        while frame is not None:
            fn = os.path.basename(frame.f_code.co_filename)
            if fn == MODULE_FILE:
                where = " at %s:%d" % (fn, frame.f_lineno)
                break
            frame = frame.f_back
        pytest.fail("Timeout: test exceeded %ss (possible infinite loop)%s" % (TIMEOUT, where), pytrace=False)
    if "exc" in box:
        raise box["exc"]
    return True


def pytest_unconfigure(config):
    if _leaked:  # a hung worker thread must not keep the process alive
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(0)
'''


@dataclass
class CaseResult:
    name: str
    passed: bool
    error_type: str = ""
    message: str = ""
    traceback: str = ""


@dataclass
class RunReport:
    compiled: bool
    cases: list[CaseResult] = field(default_factory=list)
    duration: float = 0.0
    error: str = ""  # syntax error, collection error or whole-run timeout

    @property
    def failed(self) -> list[CaseResult]:
        return [c for c in self.cases if not c.passed]

    @property
    def passed_names(self) -> set[str]:
        return {c.name for c in self.cases if c.passed}

    @property
    def ok(self) -> bool:
        return self.compiled and not self.error and bool(self.cases) and not self.failed

    def summary(self) -> str:
        if not self.compiled or self.error:
            return f"did not run ({self.error})"
        return f"{len(self.cases) - len(self.failed)} passed, {len(self.failed)} failed"


def parse_junit(xml_path: Path, report: RunReport) -> None:
    """Fill `report` from a pytest junit-xml file."""
    for tc in ET.parse(xml_path).getroot().iter("testcase"):
        name = tc.get("name") or ""
        bad = tc.find("failure")
        if bad is None:
            bad = tc.find("error")
        if bad is None:
            if tc.find("skipped") is None:
                report.cases.append(CaseResult(name, True))
            continue
        message = (bad.get("message") or "").strip()
        first_line = message.splitlines()[0] if message else ""
        if not name.startswith("test"):  # collection / import error
            report.error = first_line or "collection error"
            continue
        if "Timeout:" in first_line:
            etype = "Timeout"
        elif first_line.startswith("assert"):
            etype = "AssertionError"
        else:
            m = re.match(r"([\w.]+)", first_line)
            etype = m.group(1).split(".")[-1] if m else "Error"
        report.cases.append(CaseResult(name, False, etype, first_line, (bad.text or "") + "\n" + message))


def run_tests(module: str, code: str, test_code: str, timeout: int = 90,
              test_timeout: float = 2.0, extra_files: dict[str, str] | None = None) -> RunReport:
    """Run `test_code` (pytest) against `code`, which is importable as `module`."""
    try:
        compile(code, f"{module}.py", "exec")
    except SyntaxError as exc:
        return RunReport(compiled=False, error=f"SyntaxError: {exc.msg} (line {exc.lineno})")

    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="mas_") as tmp_name:
        tmp = Path(tmp_name)
        (tmp / f"{module}.py").write_text(code, encoding="utf-8")
        (tmp / "test_generated.py").write_text(test_code, encoding="utf-8")
        (tmp / "conftest.py").write_text(_CONFTEST.format(module_file=f"{module}.py"), encoding="utf-8")
        for rel, content in (extra_files or {}).items():
            (tmp / rel).write_text(content, encoding="utf-8")
        cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
               "--junitxml=report.xml", "test_generated.py"]
        env = {**os.environ, "MAS_TEST_TIMEOUT": str(test_timeout), "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        try:
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return RunReport(True, error=f"timeout after {timeout}s", duration=time.perf_counter() - start)

        duration = time.perf_counter() - start
        xml_path = tmp / "report.xml"
        if not xml_path.exists():
            return RunReport(True, error=(proc.stdout + proc.stderr)[-400:].strip(), duration=duration)
        report = RunReport(True, duration=duration)
        parse_junit(xml_path, report)
        return report
