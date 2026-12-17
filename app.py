"""Streamlit front end for the hotel revenue agent. Run: streamlit run app.py
Shows the answer, the tool calls with their arguments, and the audit log. Uses the rules backend unless GEMINI_API_KEY is set.
"""
import json
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from hotel_agent.agent import LOG, Agent  # noqa: E402

st.set_page_config(page_title="Hotel Revenue Copilot", layout="wide")
st.title("Hotel Revenue Copilot")
st.caption("Research prototype: every number comes from a validated, read-only tool. Capacity and walk cost are assumptions, not hotel data.")

if "agent" not in st.session_state:
    st.session_state.agent = Agent()
    st.session_state.history = []
agent = st.session_state.agent
st.sidebar.write(f"Backend: **{agent.backend}**")
st.sidebar.markdown("Try: *Recommend limits for the city hotel if walk cost is 3x* · *Is the MILP better than the rule at the resort?* · *What assumptions does the model make?*")

q = st.chat_input("Ask about forecast, overbooking limits, policy comparison, sensitivity or assumptions")
if q:
    with st.spinner("Calling tools (first call can take up to a minute)..."):
        st.session_state.history.append((q, agent.ask(q)))

for question, out in st.session_state.history:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        st.write(out["answer"])
        st.caption(f"backend: {out['backend']} · {out['seconds']} s")
        if out["tool_calls"]:
            with st.expander("Tool calls"):
                st.json(out["tool_calls"])

with st.expander("Audit log (last 20 calls)"):
    if LOG.exists():
        lines = LOG.read_text(encoding="utf-8").splitlines()[-20:]
        st.json([json.loads(x) for x in lines])
    else:
        st.write("No calls logged yet.")
