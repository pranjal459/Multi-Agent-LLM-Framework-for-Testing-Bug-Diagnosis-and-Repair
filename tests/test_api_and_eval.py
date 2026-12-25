"""Tests for the experiment harness and the FastAPI backend (offline, no API key)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from api import app  # noqa: E402
from mas_debugger.benchmark import load_suite  # noqa: E402
from mas_debugger.evaluate import SystemSpec, run_experiment, summarise, to_markdown  # noqa: E402
from mas_debugger.llm import make_llm  # noqa: E402
from mas_debugger.orchestrator import MultiAgentPipeline, SingleAgentBaseline, TraditionalTestingBaseline  # noqa: E402

client = TestClient(app)


def test_benchmark_is_valid_and_held_out_tests_discriminate():
    bugs = load_suite()
    assert len(bugs) == 28
    for b in bugs[:4]:
        assert not b.oracle(b.code).ok  # the buggy code must fail the held-out tests
        correct = (Path(__file__).resolve().parent.parent / "benchmarks" / "minibugs" / b.name / "correct.py").read_text()
        assert b.oracle(correct).ok  # and the correct code must pass them
    assert sum(1 for b in bugs if b.spec_exposes_bug is False) == 17


def test_experiment_runner_metrics():
    bugs = [b for b in load_suite() if b.name in ("last_element", "is_adult")]
    specs = [SystemSpec("Traditional testing", lambda: TraditionalTestingBaseline()),
             SystemSpec("Single-agent", lambda: SingleAgentBaseline()),
             SystemSpec("Multi-agent", lambda: MultiAgentPipeline())]
    rows = run_experiment(bugs, specs, repeats=1, workers=2)
    assert len(rows) == 6
    summary = {s["system"]: s for s in summarise(rows)}
    assert summary["Traditional testing"]["repair_success_pct"] == 0.0          # never repairs
    assert summary["Multi-agent"]["repair_success_pct"] >= 50.0                 # fixes last_element
    assert summary["Multi-agent"]["detection_pct"] is not None
    assert summary["Single-agent"]["detection_pct"] is None                     # cannot detect, never runs tests
    md = to_markdown(rows, list(summary.values()), {"suite": "minibugs", "repeats": 1, "backend": "offline", "date": "x"})
    assert "Main comparison" in md and "last_element" in md


def test_missing_api_key_fails_fast(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for provider, model in (("anthropic", None), ("gemini", "some-model")):
        try:
            make_llm(provider, model)
        except ValueError as exc:
            assert "not set" in str(exc)
        else:
            raise AssertionError("expected a ValueError for a missing key")
    assert make_llm("offline") is None


def test_api_endpoints():
    assert client.get("/health").json() == {"status": "ok"}
    names = [b["name"] for b in client.get("/benchmarks").json()]
    assert "gcd" in names and len(names) == 38
    code = client.get("/benchmarks/last_element").json()["code"]
    r = client.post("/repair", json={"code": code, "module": "last_element", "system": "multi-agent"})
    assert r.status_code == 200
    body = r.json()
    assert body["outcome"] == "fixed" and body["success"] is True and "items" in body["final_code"]
    assert body["events"] and body["llm_calls"] == 0
    assert client.post("/repair", json={"code": "def f(:", "module": "m"}).status_code == 422
    assert client.post("/repair", json={"code": "x = 1", "module": "bad name!"}).status_code == 422
    assert client.post("/repair", json={"code": "x = 1", "provider": "anthropic"}).status_code in (400, 200)


def test_rate_limit_backoff_and_fatal_errors(monkeypatch):
    import mas_debugger.llm as L
    sleeps = []
    monkeypatch.setattr(L.time, "sleep", sleeps.append)

    class Flaky(L.LLM):
        n = 0

        def _call(self, system, user, max_tokens, temperature):
            Flaky.n += 1
            if Flaky.n < 3:
                raise RuntimeError("Error code: 429 quota exceeded")
            return "ok", 1, 1

    assert Flaky().complete("s", "u") == "ok" and sleeps == [15, 30]   # waits out the rate limit

    class BadKey(L.LLM):
        def _call(self, system, user, max_tokens, temperature):
            raise RuntimeError("403 API key not valid")

    sleeps.clear()
    try:
        BadKey().complete("s", "u")
    except L.LLMError:
        pass
    else:
        raise AssertionError("a bad key must fail immediately")
    assert sleeps == []                                               # no pointless retries


def test_experiment_aborts_when_llm_keeps_failing():
    import pytest
    from mas_debugger.evaluate import ExperimentAborted
    from mas_debugger.llm import LLM

    class Boom(LLM):
        def _call(self, system, user, max_tokens, temperature):
            raise RuntimeError("403 API key not valid")

    bugs = load_suite()[:8]
    specs = [SystemSpec("Multi-agent", lambda: MultiAgentPipeline(Boom()))]
    with pytest.raises(ExperimentAborted):
        run_experiment(bugs, specs, repeats=1, workers=1)


def test_minibugs2_suite_is_valid_and_unseen():
    from mas_debugger.benchmark import load_suite
    bugs = load_suite("minibugs2")
    assert len(bugs) == 10
    assert sum(1 for b in bugs if not b.spec_exposes_bug) == 6
    names1 = {b.name for b in load_suite("minibugs")}
    assert not names1 & {b.name for b in bugs}
    for b in bugs[:3]:
        assert not b.oracle(b.code).ok
