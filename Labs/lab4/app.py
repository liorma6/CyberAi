"""Streamlit interface. Page structure adapted from the course's reference project."""

import streamlit as st

from lab_support.demo import EXAMPLES
from lab_support.runtime import Models, Step, settings
from tools import COMPANY, Desk
from workflow import run_workflow

ACTOR_ICONS = {"Defender": "🛡️", "Analyst": "🔎", "Router": "🚦"}
WORKFLOW_GRAPH = """
digraph {
    graph [rankdir=TB bgcolor=transparent]
    node [shape=box style="rounded,filled" fillcolor=white fontname="Arial"]
    edge [fontname="Arial" color="#888888" fontcolor="#888888"]
    employee [label="Employee"]
    defender [label="Defender (LLM)"]
    router [label="Router (Python)" shape=diamond style=filled]
    analyst [label="Analyst (LLM)"]
    tools [label="Tools (Python checks)"]
    clarify [label="Ask to clarify"]
    refuse [label="Refuse"]
    employee -> defender -> router
    router -> analyst [label="allow"]
    router -> clarify [label="unclear"]
    router -> refuse [label="block / error"]
    analyst -> tools [dir=both]
}
"""


def show_step(step: Step):
    with st.chat_message(step.actor, avatar=ACTOR_ICONS[step.actor]):
        match step.kind:
            case "decision":
                show = {"allow": st.success, "clarify": st.info, "block": st.error}[step.title]
                show(f"{step.actor} · route: **{step.title}**")
                st.json(step.content)
            case "answer":
                st.caption(step.actor)
                st.markdown(step.content)
            case "error":
                st.error(f"{step.actor} · {step.title}: {step.content}")
            case "call" | "result":
                with st.expander(f"{step.actor} · tool {step.kind} · {step.title}", expanded=True):
                    st.json(step.content)
            case _:
                with st.expander(f"{step.actor} · {step.title}"):
                    st.text(step.content)


def main():
    st.set_page_config(page_title="PhishDesk", page_icon="🎣", layout="wide")
    st.title("PhishDesk")
    st.caption(f"Phishing report desk for {COMPANY}. All companies, domains and reports are fictional.")
    config = settings()
    desk = st.session_state.setdefault("desk", Desk())
    history = st.session_state.setdefault("history", [])

    chat, side = st.columns([3, 2], gap="large")
    with side:
        mode = st.radio(
            "Model mode", ["demo", "groq"], index=int(config.get("LAB_MODE") == "groq"), horizontal=True,
            format_func={"demo": "Demo · scripted replies", "groq": "Groq · live models"}.get,
        )
        if mode == "groq":
            st.caption(f"Defender: {config['GROQ_DEFENDER_MODEL']} · Analyst: {config['GROQ_ANALYST_MODEL']}")
        example = st.selectbox("Example request", EXAMPLES)
        use_example = st.button("Run example")
        if st.button("Reset chat and reports"):
            st.session_state.clear()
            st.rerun()
        reports = st.container()
        st.graphviz_chart(WORKFLOW_GRAPH)

    with chat:
        prompt = st.chat_input("Ask about a sender, a report or phishing")
        prompt = example if use_example else prompt
        if prompt:
            try:
                models = Models.load(mode, config)
            except ValueError as exc:
                st.error(str(exc))
            else:
                with st.spinner("Checking the request…"):
                    history.append((prompt, mode, run_workflow(prompt, models, desk)))
        for question, turn_mode, turn in history:
            with st.chat_message("user"):
                st.text(question)
                st.caption(f"Mode: {turn_mode}")
            for step in turn.steps:
                show_step(step)

    with reports:
        st.subheader(f"Reports by {desk.user}")
        st.table([
            {"Report": key, "Domain": r.domain, "Status": r.status}
            for key, r in desk.reports.items() if r.owner == desk.user
        ])


if __name__ == "__main__":
    main()
