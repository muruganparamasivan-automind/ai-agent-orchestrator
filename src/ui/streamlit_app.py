"""
AI Agent Orchestrator - Streamlit UI
Visualizes agent plans, execution, and results in real time.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.agents.orchestrator import Orchestrator
from src.memory.memory_manager import MemoryManager
import uuid

st.set_page_config(page_title="AI Agent Orchestrator", page_icon="🤖", layout="wide")

st.markdown("""
<style>
.agent-badge {display:inline-block;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:600;margin:2px;}
.coder {background:#dbeafe;color:#1e40af;}
.analyst {background:#fef3c7;color:#92400e;}
.writer {background:#dcfce7;color:#166534;}
.researcher {background:#f3e8ff;color:#6b21a8;}
.planner {background:#ffe4e6;color:#9f1239;}
.task-card {background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:12px;margin:6px 0;}
.stat-box {background:#ffffff;border:1px solid #e5e7eb;border-radius:8px;padding:14px;text-align:center;}
</style>
""", unsafe_allow_html=True)

# ── Session init ──────────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "history" not in st.session_state:
    st.session_state.history = []
if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = None

def get_orchestrator():
    if st.session_state.orchestrator is None:
        st.session_state.orchestrator = Orchestrator(session_id=st.session_state.session_id)
    return st.session_state.orchestrator

AGENT_COLORS = {"coder": "coder", "analyst": "analyst", "writer": "writer",
                "researcher": "researcher", "planner": "planner"}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🤖 Orchestrator")
    st.caption(f"Session: `{st.session_state.session_id[:16]}...`")

    st.divider()
    st.subheader("⚙️ Settings")
    reflect = st.toggle("Enable reflection", value=True, help="Quality-check agent outputs before synthesizing")
    show_plan = st.toggle("Show execution plan", value=True)
    show_raw = st.toggle("Show raw agent outputs", value=False)

    st.divider()
    st.subheader("📚 Agent Roster")
    for agent, color in AGENT_COLORS.items():
        if agent != "planner":
            st.markdown(f"<span class='agent-badge {color}'>{agent}</span>", unsafe_allow_html=True)

    descs = {
        "coder": "Code, scripts, debugging",
        "analyst": "Data, research, business analysis",
        "writer": "Emails, reports, documentation",
        "researcher": "Topic research, comparisons"
    }
    for agent, desc in descs.items():
        st.caption(f"**{agent}**: {desc}")

    st.divider()
    if st.button("🗑️ New Session"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.history = []
        st.session_state.orchestrator = None
        st.rerun()

    st.divider()
    st.subheader("📜 Session History")
    mem = MemoryManager()
    hist = mem.get_session_history(st.session_state.session_id, limit=10)
    if hist:
        for h in hist:
            st.caption(f"• {h['task'][:50]}...")
    else:
        st.caption("No history yet")

# ── Main ──────────────────────────────────────────────────────────────────────
st.title("AI Agent Orchestrator")
st.caption("Multi-agent task execution with planning, specialist delegation, reflection & memory.")

# Display history
for run in st.session_state.history:
    with st.chat_message("user"):
        st.write(run["task"])

    with st.chat_message("assistant"):
        if show_plan and "plan" in run:
            with st.expander("🗺️ Execution Plan", expanded=False):
                plan = run["plan"]
                st.caption(f"**Strategy:** {plan.get('plan_summary', '')}")
                for t in plan.get("tasks", []):
                    color = AGENT_COLORS.get(t["agent"], "planner")
                    st.markdown(
                        f"<div class='task-card'>"
                        f"<span class='agent-badge {color}'>{t['agent']}</span> "
                        f"<strong>{t['task_id']}</strong>: {t['instruction'][:120]}"
                        f"{'<br><small>Depends on: ' + ', '.join(t['depends_on']) + '</small>' if t.get('depends_on') else ''}"
                        f"</div>",
                        unsafe_allow_html=True
                    )

        if show_raw and "results" in run:
            with st.expander("🔬 Raw Agent Outputs", expanded=False):
                for task_id, result in run["results"].items():
                    color = AGENT_COLORS.get(result["agent"], "planner")
                    st.markdown(f"<span class='agent-badge {color}'>{result['agent']}</span> **{task_id}**", unsafe_allow_html=True)
                    st.text_area("", value=result["output"], height=150, key=f"raw_{task_id}_{run.get('run_id','')}", disabled=True)

        if run.get("reflection"):
            ref = run["reflection"]
            with st.expander("🔍 Reflection", expanded=False):
                c1, c2 = st.columns(2)
                c1.metric("Quality", f"{ref.get('quality_score', 0):.0%}")
                c2.metric("Completeness", f"{ref.get('completeness', 0):.0%}")
                if ref.get("issues"):
                    st.warning("Issues: " + ", ".join(ref["issues"]))
                if ref.get("suggestions"):
                    st.info(ref["suggestions"])

        st.markdown(run.get("final_answer", ""))

        stats = run.get("stats", {})
        c1, c2, c3 = st.columns(3)
        c1.metric("Agents used", len(stats.get("agents_used", [])))
        c2.metric("Total tokens", f"{stats.get('total_tokens', 0):,}")
        c3.metric("Duration", f"{stats.get('total_duration_s', 0):.1f}s")

# Chat input
if task := st.chat_input("Enter a task for the agent team..."):
    with st.chat_message("user"):
        st.write(task)

    with st.chat_message("assistant"):
        plan_placeholder = st.empty()
        with st.spinner("Planning and executing with specialist agents..."):
            orch = get_orchestrator()
            result = orch.run(task, reflect=reflect)

        if show_plan:
            with st.expander("🗺️ Execution Plan", expanded=True):
                plan = result["plan"]
                st.caption(f"**Strategy:** {plan.get('plan_summary', '')}")
                for t in plan.get("tasks", []):
                    color = AGENT_COLORS.get(t["agent"], "planner")
                    st.markdown(
                        f"<div class='task-card'>"
                        f"<span class='agent-badge {color}'>{t['agent']}</span> "
                        f"<strong>{t['task_id']}</strong>: {t['instruction'][:120]}"
                        f"</div>",
                        unsafe_allow_html=True
                    )

        if show_raw:
            with st.expander("🔬 Raw Agent Outputs"):
                for task_id, res in result["results"].items():
                    color = AGENT_COLORS.get(res["agent"], "planner")
                    st.markdown(f"<span class='agent-badge {color}'>{res['agent']}</span> **{task_id}**", unsafe_allow_html=True)
                    st.text_area("", value=res["output"], height=150, key=f"raw_{task_id}_new", disabled=True)

        if result.get("reflection") and reflect:
            ref = result["reflection"]
            with st.expander("🔍 Reflection"):
                c1, c2 = st.columns(2)
                c1.metric("Quality", f"{ref.get('quality_score', 0):.0%}")
                c2.metric("Completeness", f"{ref.get('completeness', 0):.0%}")

        st.markdown(result["final_answer"])

        stats = result.get("stats", {})
        c1, c2, c3 = st.columns(3)
        c1.metric("Agents used", len(stats.get("agents_used", [])))
        c2.metric("Total tokens", f"{stats.get('total_tokens', 0):,}")
        c3.metric("Duration", f"{stats.get('total_duration_s', 0):.1f}s")

        st.session_state.history.append(result)
