
from __future__ import annotations

import re

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from mas_debugger.benchmark import load_suite
from mas_debugger.llm import make_llm
from mas_debugger.orchestrator import (IMPROVED, MultiAgentPipeline, PipelineConfig, SingleAgentBaseline,
                                       TraditionalTestingBaseline)

app = FastAPI(title="Multi-Agent Bug Repair API", version="0.2.0")


class RepairRequest(BaseModel):
    code: str = Field(..., max_length=20000, description="Python source with docstring examples as the spec")
    module: str = Field("module_under_test", pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    system: str = Field("multi-agent", pattern="^(multi-agent|multi-agent-improved|single-agent|traditional)$")
    provider: str = "offline"
    model: str | None = None
    max_attempts: int = Field(5, ge=1, le=10)


class EventOut(BaseModel):
    agent: str
    message: str


class RepairResponse(BaseModel):
    system: str
    outcome: str
    success: bool | None
    bug_detected: bool | None
    attempts: int
    duration_s: float
    tests_generated: int
    llm_calls: int
    tokens_in: int
    tokens_out: int
    final_code: str
    diff: str
    events: list[EventOut]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/benchmarks")
def benchmarks() -> list[dict]:
    return [{"name": b.name, "kind": b.kind, "spec_exposes_bug": b.spec_exposes_bug} for s in ("minibugs", "minibugs2") for b in load_suite(s)]


@app.get("/benchmarks/{name}")
def benchmark(name: str) -> dict:
    if not re.fullmatch(r"\w+", name):
        raise HTTPException(400, "bad name")
    for b in [x for s in ("minibugs", "minibugs2") for x in load_suite(s)]:
        if b.name == name:
            return {"name": b.name, "kind": b.kind, "code": b.code}
    raise HTTPException(404, "unknown benchmark")


@app.post("/repair", response_model=RepairResponse)
def repair(req: RepairRequest) -> RepairResponse:
    try:
        llm = make_llm(req.provider, req.model)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    cfg = PipelineConfig(max_attempts=req.max_attempts)
    if req.system == "multi-agent":
        system = MultiAgentPipeline(llm, cfg)
    elif req.system == "multi-agent-improved":
        system = MultiAgentPipeline(llm, PipelineConfig(max_attempts=req.max_attempts, **IMPROVED))
    elif req.system == "single-agent":
        system = SingleAgentBaseline(llm)
    else:
        system = TraditionalTestingBaseline(cfg)
    try:
        compile(req.code, "<request>", "exec")
    except SyntaxError as exc:
        raise HTTPException(422, f"the code has a syntax error: {exc}")
    res = system.run(req.code, req.module)
    return RepairResponse(
        system=res.system, outcome=res.outcome, success=res.success, bug_detected=res.bug_detected,
        attempts=res.attempts, duration_s=round(res.duration, 2), tests_generated=res.tests_generated,
        llm_calls=res.usage.calls, tokens_in=res.usage.input_tokens, tokens_out=res.usage.output_tokens,
        final_code=res.final_code, diff=res.diff, events=[EventOut(agent=e.agent, message=e.message) for e in res.events])
