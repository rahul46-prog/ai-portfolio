import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from engine import (
    BASE_DIR, execute_query_plan, explain_result, get_query_plan, prepare_dataframe,
)

load_dotenv()

DEFAULT_CSV = os.path.join(BASE_DIR, "data", "sales_transactions.csv")
EXAMPLES = [
    "What is the total revenue?",
    "Top region in March?",
    "Total units sold by product category?",
    "Who is the top salesperson by revenue?",
]

st.set_page_config(page_title="Sales Data Q&A Chatbot", page_icon="📊", layout="wide")


def get_groq_client():
    api_key = None
    try:
        api_key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    api_key = api_key or os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        return None
    return Groq(api_key=api_key)


def render_assistant(msg):
    st.write(msg["content"])
    table = msg.get("table")
    if table is not None and not table.empty:
        st.dataframe(table, width="stretch", hide_index=True)
    if msg.get("follow_ups"):
        st.markdown("**Suggested follow-up questions:**")
        for q in msg["follow_ups"]:
            st.markdown(f"- {q}")
    if msg.get("plan"):
        with st.expander("View Query Plan (JSON)"):
            st.json(msg["plan"])


def answer(client, df, question):
    categories = df["product_category"].dropna().unique().tolist()
    plan = get_query_plan(client, question, categories)
    result_df, note = execute_query_plan(df, plan)
    if note:
        return {"role": "assistant", "content": note, "plan": plan}
    ai = explain_result(client, question, result_df)
    return {
        "role": "assistant", "content": ai["explanation"], "table": result_df,
        "follow_ups": ai["follow_ups"], "plan": plan,
    }


# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("📁 Data")
    uploaded_file = st.file_uploader("Upload your own CSV (optional)", type=["csv"])
    st.caption("Required columns: order_id, order_date, region, product_category, units, unit_price, salesperson")
    st.header("💡 Try asking")
    for i, ex in enumerate(EXAMPLES):
        if st.button(ex, key=f"ex_{i}", width="stretch"):
            st.session_state["pending_question"] = ex
    if st.button("🗑️ Clear chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()

st.title("📊 Sales Data Q&A Chatbot")
st.caption("Ask questions in plain English. Numbers are computed by Pandas, never guessed by the AI.")

# ---------------- Load data ----------------
try:
    raw = pd.read_csv(uploaded_file) if uploaded_file else pd.read_csv(DEFAULT_CSV)
    df = prepare_dataframe(raw)
except Exception as e:
    st.error(f"Could not load data: {e}")
    st.stop()

source = uploaded_file.name if uploaded_file else "bundled sample data"
c1, c2, c3 = st.columns(3)
c1.metric("Orders", f"{len(df):,}")
c2.metric("Total revenue", f"₹{df['revenue'].sum():,.0f}")
c3.metric("Data source", source)

with st.expander("Preview data (with computed revenue)", expanded=False):
    st.dataframe(df.head(20), width="stretch", hide_index=True)

client = get_groq_client()
if client is None:
    st.warning("GROQ_API_KEY not found. Add it to a `.env` file or Streamlit Secrets, then reload.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if not st.session_state.messages:
    st.info("Ask a question below or click an example in the sidebar.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            render_assistant(msg)
        else:
            st.write(msg["content"])

typed = st.chat_input("Ask a question about your sales data (e.g., Top region in March?)")
question = typed or st.session_state.pop("pending_question", None)

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        if client is None:
            reply = {"role": "assistant", "content": "I can't answer yet: GROQ_API_KEY is not configured."}
        else:
            try:
                with st.spinner("Thinking..."):
                    reply = answer(client, df, question)
            except Exception as e:
                reply = {"role": "assistant", "content": f"Sorry, something went wrong while processing your request: {e}"}
        render_assistant(reply)
    st.session_state.messages.append(reply)
