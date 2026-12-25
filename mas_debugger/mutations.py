"""Source-level mutation templates used by the Repair agent.

Each template looks at one line of code and proposes zero or more edited
versions of it. They are the "fix vocabulary" of the offline repair agent.
In a later phase an LLM would propose patches here instead (see README).
"""
from __future__ import annotations

import re

Mutation = tuple[str, str]  # (new_line, human readable description)

_CMP = re.compile(r"(?<![<>=!\-])(<=|>=|<|>)(?![<>=])")
_CMP_SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
_ARITH = re.compile(r"(?<=\s)([+\-*/])(?=\s)")
_ARITH_SWAP = {"+": "-", "-": "+", "*": "/", "/": "*"}
_DEN = r"([\w.]+(?:\([^()]*\))?)"
_SLASH = r"\s*(?<!/)/(?!/)\s*"
_DIV_RETURN = re.compile(rf"^(\s*)return\s+(.+?){_SLASH}{_DEN}\s*$")
_DIV_ASSIGN = re.compile(rf"^(\s*)(\w+)\s*=\s*(.+?){_SLASH}{_DEN}\s*$")


def division_guard(line: str) -> list[Mutation]:
    out: list[Mutation] = []
    m = _DIV_RETURN.match(line)
    if m:
        ind, num, den = m.groups()
        for default in ("0", "None"):
            out.append((f"{ind}return {num} / {den} if {den} else {default}",
                        f"guard the division, return {default} when `{den}` is zero/empty"))
    m = _DIV_ASSIGN.match(line)
    if m:
        ind, var, num, den = m.groups()
        for default in ("0", "None"):
            out.append((f"{ind}{var} = {num} / {den} if {den} else {default}",
                        f"guard the division, use {default} when `{den}` is zero/empty"))
    return out


def comparison(line: str) -> list[Mutation]:
    out = []
    for m in _CMP.finditer(line):
        op = m.group(1)
        new = line[:m.start()] + _CMP_SWAP[op] + line[m.end():]
        out.append((new, f"change comparison `{op}` to `{_CMP_SWAP[op]}`"))
    return out


def arithmetic(line: str) -> list[Mutation]:
    out = []
    for m in _ARITH.finditer(line):
        op = m.group(1)
        new = line[:m.start()] + _ARITH_SWAP[op] + line[m.end():]
        out.append((new, f"swap operator `{op}` for `{_ARITH_SWAP[op]}`"))
    return out


def range_bounds(line: str) -> list[Mutation]:
    out = []
    for m in re.finditer(r"range\(([^()]*)\)", line):
        args = [a.strip() for a in m.group(1).split(",")]
        if len(args) == 1 and args[0]:
            n = args[0]
            variants = [f"1, {n} + 1", f"{n} + 1", f"{n} - 1"]
        elif len(args) == 2:
            a, b = args
            variants = [f"{a}, {b} + 1", f"{a}, {b} - 1", f"{a} + 1, {b}", f"{a} - 1, {b}"]
        else:
            continue
        for v in variants:
            out.append((line[:m.start()] + f"range({v})" + line[m.end():],
                        f"adjust loop bound to `range({v})`"))
    for m in re.finditer(r"range\(len\((\w+)\)\)", line):
        x = m.group(1)
        for v in (f"len({x}) - 1", f"len({x}) + 1"):
            out.append((line[:m.start()] + f"range({v})" + line[m.end():],
                        f"adjust loop bound to `range({v})`"))
    return out


def index_fix(line: str) -> list[Mutation]:
    out = []
    for m in re.finditer(r"\[len\((\w+)\)\]", line):
        x = m.group(1)
        out.append((line[:m.start()] + f"[len({x}) - 1]" + line[m.end():],
                    f"use last valid index `len({x}) - 1`"))
    for m in re.finditer(r"\[(\w+) \+ 1\]", line):
        out.append((line[:m.start()] + f"[{m.group(1)}]" + line[m.end():],
                    "remove the `+ 1` from the index"))
    return out


def const_tweak(line: str) -> list[Mutation]:
    out = []
    for m in re.finditer(r"(?<![\w.'\"])(\d+)(?![\w.'\"])", line):
        n = int(m.group(1))
        for new_n in (n + 1, n - 1):
            out.append((line[:m.start()] + str(new_n) + line[m.end():],
                        f"change constant {n} to {new_n}"))
    return out


def swap_args(line: str) -> list[Mutation]:
    """f(a, b) -> f(b, a) for two-argument calls (typical copy/paste bug, e.g. gcd(a % b, b))."""
    out = []
    for m in re.finditer(r"(\w+)\(([^(),]+),\s*([^(),]+)\)", line):
        fn, a, b = m.groups()
        if fn in ("range", "print", "isinstance", "min", "max", "pow"):
            continue
        out.append((line[:m.start()] + f"{fn}({b.strip()}, {a.strip()})" + line[m.end():],
                    f"swap the two arguments of `{fn}(...)`"))
    return out


def boolop(line: str) -> list[Mutation]:
    out = []
    for old, new in ((" and ", " or "), (" or ", " and "), (" == ", " != "), (" != ", " == ")):
        if old in line:
            out.append((line.replace(old, new, 1), f"replace `{old.strip()}` with `{new.strip()}`"))
    m = re.search(r"\bnot\s+", line)
    if m:
        out.append((line[:m.start()] + line[m.end():], "remove a `not`"))
    return out


_BY_CATEGORY = {
    "swap_args": swap_args,
    "boolop": boolop,
    "division": division_guard,
    "comparison": comparison,
    "arithmetic": arithmetic,
    "range": range_bounds,
    "index": index_fix,
    "const": const_tweak,
}

# Which templates to try first, given the diagnosed bug type.
# "param_guard" (insert an early-return guard) is handled by the Repair agent.
PRIORITY = {
    "infinite_loop": ["comparison", "arithmetic", "range", "swap_args", "const", "index", "boolop"],
    "division_by_zero": ["division", "param_guard", "comparison"],
    "index_error": ["index", "param_guard", "range", "const"],
    "type_error": ["param_guard", "arithmetic"],
    "wrong_output": ["comparison", "range", "arithmetic", "swap_args", "boolop", "index", "division", "const"],
    "runtime_error": ["param_guard", "index", "comparison", "range", "swap_args", "arithmetic", "division", "boolop", "const"],
    # No diagnosis available (single-agent baseline): generic order.
    "unknown": ["division", "comparison", "range", "index", "arithmetic", "swap_args", "boolop", "param_guard", "const"],
}


def for_line(category: str, line: str) -> list[Mutation]:
    return _BY_CATEGORY[category](line)
