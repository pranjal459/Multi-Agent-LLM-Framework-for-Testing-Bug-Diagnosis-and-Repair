import os

import streamlit as st

from mas_debugger.benchmark import load_suite
from mas_debugger.llm import PRESETS, make_llm
from mas_debugger.orchestrator import (IMPROVED, MultiAgentPipeline, PipelineConfig, SingleAgentBaseline,
                                       TraditionalTestingBaseline)

st.set_page_config(page_title="Multi-Agent Bug Repair", page_icon="🛠️", layout="wide")
st.title("Multi-Agent LLM Framework for Testing, Bug Diagnosis and Repair")
st.caption("Code Analysis → Test Generation → run tests → Bug Diagnosis → Repair → Verification (loop). "
           "The Verification agent executes every patch; it never just asks a model if the fix looks right.")

PUBLIC_DEMO = os.environ.get("MAS_PUBLIC_DEMO", "0") == "1"  # set to 1 on the hosted site: no custom code, Groq default
bugs = {b.name: b for s in ("minibugs", "minibugs2") for b in load_suite(s)}
with st.sidebar:
    st.header("Settings")
    choice = st.selectbox("Buggy program", list(bugs) if PUBLIC_DEMO else list(bugs) + ["Custom code"])
    system_name = st.radio("System", ["Multi-agent (proposed)", "Multi-agent (improved)", "Single-agent (baseline)",
                                      "Traditional testing (baseline A)"])
    _prov = ["offline", "anthropic", *PRESETS]
    provider = st.selectbox("Agents backend", _prov, index=_prov.index("groq") if PUBLIC_DEMO and "groq" in _prov else 0)
    model = st.text_input("Model name", value="claude-haiku-5-5" if provider == "anthropic" else "",
                          disabled=provider == "offline")
    max_attempts = st.slider("Repair attempts", 1, 8, 5)
    if provider not in ("offline", "ollama"):
        env = "ANTHROPIC_API_KEY" if provider == "anthropic" else PRESETS.get(provider, (None, "OPENAI_API_KEY"))[1]
        st.caption(f"Reads the key from the `{env}` environment variable "
                   f"({'set' if os.environ.get(env) else 'NOT set'}).")

if choice == "Custom code":
    module = "custom_module"
    code = st.text_area("Python code (docstring `>>>` examples act as the specification)", height=240,
                        value='def double(x):\n    """\n    >>> double(3)\n    6\n    """\n    return x + 2\n')
else:
    module, code = choice, bugs[choice].code
    st.subheader(f"Buggy code: {choice}.py")
    st.code(code, language="python")

if st.button("Run", type="primary"):
    try:
        llm = make_llm(provider, model or None)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    cfg = PipelineConfig(max_attempts=max_attempts)
    if system_name.startswith("Multi-agent (improved)"):
        system = MultiAgentPipeline(llm, PipelineConfig(max_attempts=max_attempts, **IMPROVED))
    elif system_name.startswith("Multi"):
        system = MultiAgentPipeline(llm, cfg)
    elif system_name.startswith("Single"):
        system = SingleAgentBaseline(llm)
    else:
        system = TraditionalTestingBaseline(cfg)
    with st.spinner("Agents working..."):
        result = system.run(code, module)
    st.subheader("Agent trace")
    for ev in result.events:
        st.markdown(f"**{ev.agent}** — {ev.message}")
    if result.outcome == "fixed":
        st.success(f"Verified fix after {result.attempts} attempt(s) in {result.duration:.1f}s")
    elif result.outcome == "fixed_low_confidence":
        st.success("Fix kept with LOW confidence: all docstring tests pass, but some LLM-written tests still fail "
                   "(they may be wrong).")
    elif result.outcome == "no_bug":
        st.info("The generated tests all pass, so no bug was detected.")
    elif result.outcome == "detect_only":
        st.warning("Traditional testing detects failures but does not repair anything.")
    elif result.outcome == "unverified":
        st.warning("The single agent applied a patch without verifying it.")
    else:
        st.error("No verified fix found.")
    if llm:
        u = result.usage
        st.caption(f"LLM usage: {u.calls} calls, {u.input_tokens} input / {u.output_tokens} output tokens")
    if result.diff:
        st.subheader("Patch")
        st.code(result.diff, language="diff")
        st.subheader("Final code")
        st.code(result.final_code, language="python")
    with st.expander("Generated tests"):
        st.code(result.test_code or "(none)", language="python")