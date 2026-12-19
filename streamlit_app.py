"""Streamlit frontend for the Advanced RAG IT Support Assistant.

Talks to the FastAPI backend (app/main.py). Start the backend first:
    uvicorn app.main:app --reload
then:
    streamlit run streamlit_app.py
"""
import os

import requests
import streamlit as st

st.set_page_config(page_title="IT Support Assistant (RAG)", page_icon="🛠️", layout="wide")

DEFAULT_API = os.getenv("API_URL", "http://localhost:8000")
CATEGORIES = ["All", "Account Access", "Network", "Security", "Hardware", "Software", "HR Policies"]
ROLES = ["employee", "it_admin", "security"]

# ---------------- sidebar: settings sent to the backend ----------------
with st.sidebar:
    st.header("Settings")
    api_url = st.text_input("Backend URL", DEFAULT_API)
    role = st.selectbox("User role", ROLES, help="Sent as the X-User-Role header; controls which documents you can see.")
    mode = st.radio("Retrieval mode", ["hybrid", "dense", "keyword"], help="dense = embeddings, keyword = BM25, hybrid = both fused with RRF")
    top_k = st.slider("Chunks to retrieve (top_k)", 1, 10, 4)
    category = st.selectbox("Category filter", CATEGORIES)
    min_score = st.slider("Minimum keyword overlap", 0.0, 1.0, 0.0, 0.05)
    if st.button("Check backend"):
        try:
            st.success(requests.get(f"{api_url}/health", timeout=5).json())
        except Exception as exc:
            st.error(f"Backend not reachable: {exc}")
    if st.button("Clear chat"):
        st.session_state.history = []

st.title("🛠️ IT Support Assistant")
st.caption("Answers come only from the indexed IT support documents, with citations.")

tab_chat, tab_sources, tab_eval = st.tabs(["Ask", "Documents", "Evaluation results"])

# ---------------- chat tab ----------------
with tab_chat:
    if "history" not in st.session_state:
        st.session_state.history = []

    def show_answer(item):
        st.markdown(item["answer"])
        if item.get("citations"):
            with st.expander(f"Sources ({len(item['citations'])})"):
                for c in item["citations"]:
                    st.markdown(f"**{c['label']} {c['source']}** · {c.get('category')} · v{c.get('version')}")
                    st.caption(c.get("snippet", ""))
        if item.get("latency_ms") is not None:
            st.caption(f"mode: {item['mode']} · latency: {item['latency_ms']} ms")

    for turn in st.session_state.history:
        with st.chat_message("user"):
            st.markdown(turn["question"])
        with st.chat_message("assistant"):
            show_answer(turn)

    if question := st.chat_input("e.g. How do I reset a forgotten password?"):
        with st.chat_message("user"):
            st.markdown(question)
        payload = {"question": question, "mode": mode, "top_k": top_k, "min_score": min_score}
        if category != "All":
            payload["category"] = category
        with st.chat_message("assistant"):
            with st.spinner("Searching documents..."):
                try:
                    resp = requests.post(f"{api_url}/ask", json=payload, headers={"X-User-Role": role}, timeout=120)
                    if resp.ok:
                        data = resp.json()
                        item = {"question": question, "answer": data["answer"], "citations": data.get("citations", []),
                                "latency_ms": data.get("latency_ms"), "mode": mode}
                    else:
                        item = {"question": question, "answer": f"⚠️ Error {resp.status_code}: {resp.json().get('detail', resp.text)}",
                                "citations": [], "latency_ms": None, "mode": mode}
                except Exception as exc:
                    item = {"question": question, "answer": f"⚠️ Could not reach the backend at {api_url}: {exc}",
                            "citations": [], "latency_ms": None, "mode": mode}
            show_answer(item)
        st.session_state.history.append(item)

# ---------------- documents tab ----------------
with tab_sources:
    if st.button("Load documents visible to this role"):
        try:
            rows = requests.get(f"{api_url}/sources", headers={"X-User-Role": role}, timeout=30).json()["sources"]
            st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Could not load documents: {exc}")

# ---------------- evaluation tab ----------------
with tab_eval:
    st.write("Results of `python -m app.evaluation` (read from the backend `/metrics` endpoint).")
    if st.button("Load evaluation results"):
        try:
            data = requests.get(f"{api_url}/metrics", timeout=30).json()
            if "retrieval" not in data:
                st.info(data.get("message", "No metrics yet."))
            else:
                rows = [{"chunk setting": cfg, "mode": mode, **vals}
                        for cfg, modes in data["retrieval"].items() for mode, vals in modes.items()]
                st.dataframe(rows, use_container_width=True)
                if "answers" in data:
                    st.subheader(f"Answer quality (chunk setting {data.get('answer_config')}, hybrid)")
                    st.json(data["answers"])
        except Exception as exc:
            st.error(f"Could not load metrics: {exc}")
