"""Unit tests for the framework itself. Run:  python -m pytest tests -q

The LLM paths are exercised with a ScriptedLLM (canned replies), so no API key is needed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mas_debugger.agents import CodeAnalysisAgent, TestGenerationAgent  # noqa: E402
from mas_debugger.llm import ScriptedLLM, Usage  # noqa: E402
from mas_debugger.llm_agents import extract_code_block, extract_json  # noqa: E402
from mas_debugger.orchestrator import (ABLATIONS, MultiAgentPipeline, PipelineConfig,  # noqa: E402
                                       SingleAgentBaseline, TraditionalTestingBaseline)
from mas_debugger.sandbox import run_tests  # noqa: E402

BUGGY_LAST = '''def last_element(items):
    """Return the last element of a list, or None if the list is empty.

    >>> last_element([1, 2, 3])
    3
    >>> print(last_element([]))
    None
    """
    return items[len(items)]
'''
FIXED_LAST = BUGGY_LAST.replace("    return items[len(items)]\n",
                                "    if not items:\n        return None\n    return items[-1]\n")
WRONG_LAST = BUGGY_LAST.replace("items[len(items)]", "items[0]")

LLM_TESTS = '''```python
import pytest

def test_single():
    assert last_element([7]) == 7

def test_strings():
    assert last_element(["a", "b"]) == "b"

@pytest.mark.parametrize("x", [1])
def test_param_is_dropped(x):
    assert True
```'''


def scripted(repairs):
    """Canned LLM: test-writer, diagnoser and repairer answer according to their system prompt."""
    state = {"i": 0}

    def reply(system, user):
        if "test engineer" in system:
            return LLM_TESTS
        if "expert debugger" in system:
            return '{"function": "last_element", "line": 9, "bug_type": "index_error", "root_cause": "index len(items) is out of range"}'
        i = state["i"]
        state["i"] += 1
        return repairs[min(i, len(repairs) - 1)]
    return ScriptedLLM(reply)


# ---------------------------------------------------------------- helpers
def test_extract_code_block_and_json():
    assert extract_code_block("hi\n```python\nx = 1\n```\nbye") == "x = 1\n"
    assert extract_code_block("def f():\n    pass") is not None
    assert extract_code_block("no code here") is None
    assert extract_json('Sure! {"line": 3, "note": "a } brace in text"} done') == {"line": 3, "note": "a } brace in text"}
    assert extract_json("nothing") is None


# ---------------------------------------------------------------- sandbox
def test_sandbox_reports_failures_and_timeouts():
    ok = run_tests("m", "def f(x):\n    return x + 1\n", "from m import f\ndef test_a():\n    assert f(1) == 2\n")
    assert ok.ok
    bad = run_tests("m", "def f(x):\n    return x\n", "from m import f\ndef test_a():\n    assert f(1) == 2\n")
    assert bad.failed and bad.failed[0].error_type == "AssertionError"
    hang = run_tests("m", "def f(x):\n    while True:\n        x += 1\n",
                     "from m import f\ndef test_a():\n    f(1)\n\ndef test_b():\n    assert True\n", test_timeout=1)
    assert [c.error_type for c in hang.failed] == ["Timeout"]
    assert any(f"m.py:{n}" in hang.failed[0].message for n in (2, 3))  # location of the hang is reported
    assert "test_b" in hang.passed_names  # the run continued after the hang
    syntax = run_tests("m", "def f(:\n", "def test_a():\n    pass\n")
    assert not syntax.compiled


# ---------------------------------------------------------------- analysis
def test_analysis_reads_module_level_examples():
    code = 'def gcd(a, b):\n    return a\n\n"""\nExample:\n    >>> gcd(35, 21)\n    7\n"""\n'
    fn = CodeAnalysisAgent().run(code, "g").get("gcd")
    assert fn.examples == [("gcd(35, 21)", "7")]
    tests = TestGenerationAgent(edge=False).run(CodeAnalysisAgent().run(code, "g"))
    assert "gcd(35, 21) == 7" in tests.code


# ---------------------------------------------------------------- rule-based (offline) pipeline
def test_offline_multi_agent_fixes_and_baselines_behave():
    res = MultiAgentPipeline().run(BUGGY_LAST, "last_item")
    assert res.success and res.outcome == "fixed" and res.attempts >= 1
    assert run_tests("last_item", res.final_code, "from last_item import last_element\n"
                     "def test_a():\n    assert last_element([1, 2]) == 2\n"
                     "def test_b():\n    assert last_element([]) is None\n").ok
    single = SingleAgentBaseline().run(BUGGY_LAST, "last_item")
    assert single.success is None  # never verifies
    trad = TraditionalTestingBaseline().run(BUGGY_LAST, "last_item")
    assert trad.bug_detected is True and trad.final_code == BUGGY_LAST  # detects, never repairs


def test_no_bug_is_reported_as_such():
    res = MultiAgentPipeline().run(FIXED_LAST, "last_item")
    assert res.outcome == "no_bug" and res.bug_detected is False and res.attempts == 0


# ---------------------------------------------------------------- LLM pipeline (scripted)
def test_llm_pipeline_retries_with_feedback_and_counts_tokens():
    llm = scripted([f"```python\n{WRONG_LAST}```\nuse the first item", f"```python\n{FIXED_LAST}```\nguard + last item"])
    res = MultiAgentPipeline(llm).run(BUGGY_LAST, "last_item")
    assert res.success and res.outcome == "fixed" and res.attempts == 2
    assert res.usage.calls >= 4 and res.usage.input_tokens > 0 and res.usage.output_tokens > 0
    assert res.usage.cost(1.0, 2.0) > 0
    # the second repair prompt must mention the rejected first attempt
    repair_prompts = [u for s, u in llm.prompts if "program-repair" in s]
    assert "do not repeat" in repair_prompts[1].lower() and "items[0]" in repair_prompts[1]
    # LLM tests were merged; the parametrized one was dropped
    assert "test_llm_single" in res.test_code and "param_is_dropped" not in res.test_code


def test_llm_pipeline_survives_unusable_replies():
    llm = scripted(["I think the bug is on line 9.", "```python\ndef broken(:\n```", f"```python\n{FIXED_LAST}```"])
    res = MultiAgentPipeline(llm, PipelineConfig(max_attempts=4)).run(BUGGY_LAST, "last_item")
    assert res.success and res.attempts == 3


def test_attempt_limit_and_ablations():
    llm = scripted([f"```python\n{WRONG_LAST}```"])
    res = MultiAgentPipeline(llm, PipelineConfig(max_attempts=2)).run(BUGGY_LAST, "last_item")
    assert res.success is False and res.outcome == "limit" and res.attempts == 2
    for name, kwargs in ABLATIONS.items():
        llm = scripted([f"```python\n{FIXED_LAST}```"])
        r = MultiAgentPipeline(llm, PipelineConfig(**kwargs), label=name).run(BUGGY_LAST, "last_item")
        assert r.success, name
    no_diag = scripted([f"```python\n{FIXED_LAST}```"])
    MultiAgentPipeline(no_diag, PipelineConfig(use_diagnosis=False)).run(BUGGY_LAST, "last_item")
    assert not any("expert debugger" in s for s, _ in no_diag.prompts)  # diagnosis agent really skipped


def test_single_agent_llm_never_runs_tests():
    llm = ScriptedLLM([f"```python\n{WRONG_LAST}```"])
    res = SingleAgentBaseline(llm).run(BUGGY_LAST, "last_item")
    assert res.success is None and res.final_code == WRONG_LAST and res.usage.calls == 1
    assert Usage(1, 1_000_000, 0).cost(3.0, 15.0) == 3.0


# ---------------------------------------------------------------- regressions found on Windows
def test_non_ascii_characters_survive_the_sandbox():
    code = 'def f(s):\n    return s.count("ā")\n'
    tests = 'from m import f\n\n\ndef test_a():\n    assert f("aāā") == 2\n'
    assert run_tests("m", code, tests).ok


def test_program_without_examples_does_not_crash():
    code = "def f(x):\n    return x + 1\n"            # no docstring examples = no spec tests
    llm = ScriptedLLM(lambda system, user: "```python\n```" if "test engineer" in system else "{}")
    res = MultiAgentPipeline(llm).run(code, "m")
    assert res.outcome == "error" and res.success is False   # reported cleanly, no IndexError
    assert MultiAgentPipeline().run(code, "m").outcome == "error"


# ---------------------------------------------------------------- improved multi-agent design
from mas_debugger.orchestrator import IMPROVED  # noqa: E402

WRONG_TESTS = '''```python
def test_ok():
    assert last_element([7]) == 7

def test_wrong_expectation():
    assert last_element([1, 2]) == 1   # WRONG on purpose: the last element of [1, 2] is 2
```'''


def scripted_improved(oneshot_reply, repair_reply, tests=LLM_TESTS):
    def reply(system, user):
        if "test engineer" in system:
            return tests
        if "expert debugger" in system:
            return '{"function": "last_element", "line": 9, "bug_type": "index_error", "root_cause": "x"}'
        if "contains a bug" in system:
            return oneshot_reply
        return repair_reply
    return ScriptedLLM(reply)


def test_improved_one_shot_fix_is_verified_and_skips_the_loop():
    llm = scripted_improved(f"```python\n{FIXED_LAST}```", "unused")
    res = MultiAgentPipeline(llm, PipelineConfig(**IMPROVED)).run(BUGGY_LAST, "last_item")
    assert res.success and res.outcome == "fixed" and res.attempts == 1
    systems = [s for s, _ in llm.prompts]
    assert not any("expert debugger" in s or "program-repair" in s for s in systems)  # no diagnosis, no loop
    assert any("docstrings" in s for s in systems)                                    # keep_docstrings instruction sent


def test_improved_falls_back_to_the_loop_when_the_one_shot_fix_fails_verification():
    llm = scripted_improved(f"```python\n{WRONG_LAST}```", f"```python\n{FIXED_LAST}```")
    res = MultiAgentPipeline(llm, PipelineConfig(**IMPROVED)).run(BUGGY_LAST, "last_item")
    assert res.success and res.outcome == "fixed" and res.attempts == 2
    repair_prompts = [u for s, u in llm.prompts if "program-repair" in s]
    assert "one-shot LLM patch" in repair_prompts[0]      # the repairer is told what the one-shot attempt did


def test_wrong_llm_tests_trap_the_original_loop_but_not_the_improved_one():
    fixed = f"```python\n{FIXED_LAST}```"
    original = MultiAgentPipeline(scripted_improved("x", fixed, WRONG_TESTS)).run(BUGGY_LAST, "last_item")
    assert original.outcome == "limit" and original.attempts == 5          # burns every attempt on a wrong test
    assert original.final_code == FIXED_LAST                                 # (the verifier still keeps the good patch)

    cfg = PipelineConfig(trust_spec=True)
    improved = MultiAgentPipeline(scripted_improved("x", fixed, WRONG_TESTS), cfg).run(BUGGY_LAST, "last_item")
    assert improved.outcome == "fixed_low_confidence" and improved.success is True
    assert improved.attempts == 3 and improved.final_code == FIXED_LAST     # stops early, keeps the fix


def test_improved_works_offline_too():
    res = MultiAgentPipeline(None, PipelineConfig(**IMPROVED)).run(BUGGY_LAST, "last_item")
    assert res.success and res.outcome == "fixed"
