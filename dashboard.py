import streamlit as st
import pandas as pd
import os

st.set_page_config(
    page_title="Claude AI Ops Monitor",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ Claude AI Ops Monitoring Dashboard")
st.caption("Real-time observability for Anthropic Claude API usage · cost · reliability")

LOG_FILE = "logs/usage_log.csv"

@st.cache_data(ttl=30)
def load_data():
    if not os.path.exists(LOG_FILE):
        return pd.DataFrame()
    df = pd.read_csv(LOG_FILE, parse_dates=["timestamp"])
    return df

df = load_data()

if df.empty:
    st.warning("No data yet — run python claude_monitor.py first to generate logs.")
    st.stop()

col1, col2, col3, col4, col5 = st.columns(5)

total_calls   = len(df)
success_calls = len(df[df["status"] == "success"])
error_calls   = len(df[df["status"] == "error"])
error_rate    = round((error_calls / total_calls) * 100, 1) if total_calls else 0
total_cost    = round(df["estimated_cost_usd"].sum(), 4)
avg_latency   = round(df["latency_ms"].mean())
total_tokens  = int(df["input_tokens"].sum() + df["output_tokens"].sum())

col1.metric("Total API Calls",  total_calls)
col2.metric("Success Rate",     f"{100 - error_rate}%")
col3.metric("Error Rate",       f"{error_rate}%", delta=f"{error_calls} errors", delta_color="inverse")
col4.metric("Total Cost (USD)", f"${total_cost}")
col5.metric("Avg Latency",      f"{avg_latency}ms")

st.divider()

col_a, col_b = st.columns(2)

with col_a:
    st.subheader("Cost per call over time")
    cost_chart = df[df["status"] == "success"][["timestamp", "estimated_cost_usd"]].set_index("timestamp")
    st.line_chart(cost_chart)

with col_b:
    st.subheader("Latency (ms) over time")
    latency_chart = df[df["status"] == "success"][["timestamp", "latency_ms"]].set_index("timestamp")
    st.line_chart(latency_chart)

col_c, col_d = st.columns(2)

with col_c:
    st.subheader("Token usage per call")
    token_df = df[df["status"] == "success"][["timestamp", "input_tokens", "output_tokens"]].set_index("timestamp")
    st.bar_chart(token_df)

with col_d:
    st.subheader("Call status breakdown")
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]
    st.dataframe(status_counts, hide_index=True, use_container_width=True)

st.divider()
st.subheader("Full usage log")
st.dataframe(
    df.sort_values("timestamp", ascending=False),
    use_container_width=True,
    hide_index=True
)

if st.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()