import json
import urllib.request
import streamlit as st
import pandas as pd
from utils import calculations as calc
from utils.chart_utils import build_chart
from utils.state import select_dataset, page_header, show_df, show_fig, is_dark

SUGGESTIONS = ["What are the important findings?", "Which product generates the highest revenue?", "What are the monthly trends?",
               "Which region performs poorly?", "What are the unusual values?", "What business recommendations can you provide?"]


def llm_polish(cfg, question, facts):
    """Optional: send ONLY the computed facts (never raw rows) to an OpenAI-compatible endpoint to rephrase them."""
    body = {"model": cfg["model"], "messages": [
        {"role": "system", "content": "You are a data analyst. Explain the verified facts simply. Use only the numbers given; never invent figures."},
        {"role": "user", "content": f"Question: {question}\n\nVerified facts:\n{facts}"}]}
    req = urllib.request.Request(cfg["base_url"].rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg['key']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def render():
    page_header("AI Data Analyst", "Ask questions in plain English. Every number is calculated from your data.")
    name, e = select_dataset()
    if not e: return
    df = e["df"]
    with st.expander("⚙ Optional external AI (off by default)"):
        st.caption("Without this, the built-in rule-based analyst answers everything. If enabled, only the computed summary text "
                   "(not your rows) is sent to the endpoint you configure. Your key is kept in memory for this session only.")
        on = st.checkbox("I consent to sending computed summaries to an external AI service")
        base = st.text_input("Base URL", "https://api.openai.com/v1"); model = st.text_input("Model", "gpt-4o-mini"); key = st.text_input("API key", type="password")
        st.session_state.ai_cfg = {"on": on and bool(key), "base_url": base, "model": model, "key": key}
    cols = st.columns(3)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 3].button(s, key=f"sg{i}"): st.session_state["_pending_q"] = s
    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["text"])
            if m.get("table") is not None: show_df(m["table"])
    q = st.chat_input("Ask about your data...") or st.session_state.pop("_pending_q", None)
    if q:
        st.session_state.chat.append({"role": "user", "text": q})
        with st.chat_message("user"): st.markdown(q)
        with st.chat_message("assistant"):
            res = calc.answer_question(df, q); text = res["text"]
            cfg = st.session_state.ai_cfg
            if cfg.get("on"):
                try: text = llm_polish(cfg, q, res["text"])
                except Exception as ex: st.warning(f"External AI unavailable ({ex}); showing the built-in answer.")
            st.markdown(text)
            if res["table"] is not None: show_df(res["table"])
            if res["chart"]:
                kind, x, y = res["chart"]
                try:
                    k = {"bar": "Bar", "line": "Line", "scatter": "Scatter", "box": "Box"}[kind]
                    fig = build_chart(k, res["table"] if kind in ("bar", "line") else df, x, y, agg="sum", dark=is_dark(), title=q[:60])
                    show_fig(fig, f"chat_{len(st.session_state.chat)}")
                except Exception: pass
        st.session_state.chat.append({"role": "assistant", "text": text, "table": res["table"]})
    if st.session_state.chat and st.button("Clear conversation"): st.session_state.chat = []; st.rerun()
