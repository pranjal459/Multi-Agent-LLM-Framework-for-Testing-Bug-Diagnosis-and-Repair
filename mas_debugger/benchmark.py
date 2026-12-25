"""Benchmark loading.

The agents only ever see `Bug.code` (the buggy file, with its docstring specification).
`Bug.oracle_tests` are HELD-OUT reference tests used solely by the evaluator to judge a
repair; no agent receives them.

MiniBugs (benchmarks/minibugs) is the built-in suite: 28 programs, one injected bug each,
generated and validated by tools/make_minibugs.py. To use another suite, put a folder per bug
in benchmarks/<suite>/ with  <name>/<name>.py  (buggy)  and  <name>/test_reference.py  (held out).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .sandbox import RunReport, run_tests

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Bug:
    name: str
    module: str
    code: str
    oracle_tests: str
    kind: str = ""
    suite: str = ""
    spec_exposes_bug: bool | None = None

    def oracle(self, code: str, test_timeout: float = 10.0) -> RunReport:
        return run_tests(self.module, code, self.oracle_tests, test_timeout=test_timeout)


def load_suite(suite: str = "minibugs", root: Path | None = None) -> list[Bug]:
    base = (root or ROOT / "benchmarks") / suite
    if not base.is_dir():
        raise FileNotFoundError(f"benchmark suite not found: {base}")
    manifest = {}
    if (base / "manifest.json").exists():
        manifest = {m["name"]: m for m in json.loads((base / "manifest.json").read_text(encoding="utf-8"))}
    bugs = []
    for d in sorted(p for p in base.iterdir() if p.is_dir() and (p / f"{p.name}.py").exists()):
        info = manifest.get(d.name, {})
        bugs.append(Bug(d.name, d.name, (d / f"{d.name}.py").read_text(encoding="utf-8"),
                        (d / "test_reference.py").read_text(encoding="utf-8"),
                        info.get("kind", ""), suite, info.get("spec_exposes_bug")))
    return bugs
