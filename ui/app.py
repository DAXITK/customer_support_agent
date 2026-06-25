import asyncio
import os
import sys
from pathlib import Path
import streamlit as st

# Windows fix: reuse event loop instead of creating a new one each call
import asyncio

def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Customer Support AI", layout="wide")

if "messages"       not in st.session_state: st.session_state.messages = []
if "ingested_files" not in st.session_state: st.session_state.ingested_files = []
if "pending_q"      not in st.session_state: st.session_state.pending_q = None

with st.sidebar:
    st.title("Configuration")
    st.subheader("Upload Policy Documents")
    uploaded = st.file_uploader("Choose PDF files", type=["pdf"], accept_multiple_files=True)
    if uploaded:
        Path("uploads").mkdir(exist_ok=True)
        for file in uploaded:
            if file.name not in st.session_state.ingested_files:
                p = Path("uploads") / file.name
                p.write_bytes(file.read())
                with st.spinner(f"Ingesting {file.name}..."):
                    try:
                        from mcp_server.server import ingest_policy_pdf
                        result = ingest_policy_pdf(str(p))
                        st.session_state.ingested_files.append(file.name)
                        st.success(result)
                    except Exception as e:
                        st.error(f"Ingest error: {e}")

    if st.session_state.ingested_files:
        st.markdown("**Ingested files:**")
        for f in st.session_state.ingested_files:
            st.markdown(f"- `{f}`")

    st.markdown("---")
    st.subheader("Sample Questions")
    samples = [
        "Give me an overview of customer Ema profile and support tickets.",
        "What is the current refund policy?",
        "Show all open and in-progress tickets.",
        "What is Priya Sharma subscription tier?",
        "How many Premium customers do we have?",
    ]
    for q in samples:
        if st.button(q, use_container_width=True):
            st.session_state.pending_q = q

    st.markdown("---")
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.title("Customer Support AI Assistant")
st.caption("Powered by LangGraph | FastMCP | Ollama | Qwen2.5:7B")
st.markdown("---")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.session_state.pending_q
st.session_state.pending_q = None
typed = st.chat_input("Ask about customers, tickets, or company policies...")
if typed:
    user_input = typed

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                from agents.graph import chat
                response = run_async(chat(user_input))
            except Exception as e:
                response = f"Error: {e}"
        st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()