"""
Streamlit dashboard for the trading post-mortem multi-agent pipeline.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is a convenience, not a hard requirement
    def load_dotenv() -> None:
        pass

from src.graph import run_pipeline

load_dotenv()

st.set_page_config(page_title="Trading Post-Mortem AI", page_icon="📊", layout="wide")

st.title("📊 AI Trading Post-Mortem Pipeline")
st.caption(
    "Multi-agent system (LangGraph + Claude) for auditing options-trading logs — "
    "with zero silent data loss."
)

uploaded_file = st.file_uploader("Upload trading log", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    if uploaded_file.name.endswith(("xlsx", "xls")):
        df_preview = pd.read_excel(uploaded_file)
        raw_csv = df_preview.to_csv(index=False)
    else:
        raw_csv = uploaded_file.getvalue().decode("utf-8")
        df_preview = pd.read_csv(uploaded_file)

    with st.expander("Preview uploaded data", expanded=False):
        st.dataframe(df_preview, use_container_width=True)

    if st.button("Run pipeline", type="primary"):
        with st.spinner("Running validation → ingestion → enrichment → synthesis..."):
            try:
                final_state = run_pipeline(raw_csv)
            except Exception as exc:
                st.error(f"Pipeline crashed: {exc}")
                st.stop()

        trades = final_state.get("parsed_trades", [])
        logs = final_state.get("validation_logs", [])
        critique = final_state.get("session_critique", "")

        # --- Executive summary metrics ---
        st.subheader("Executive Summary")
        if trades:
            total_profit = sum(t.get("shown_profit", 0) for t in trades)
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Shown Profit", f"{total_profit:,.2f}")
            col2.metric("Trades Parsed", len(trades))
            col3.metric(
                "Instruments",
                len({t.get("instrument_name") for t in trades if t.get("instrument_name")}),
            )
        else:
            st.info("No trades were parsed for this dataset.")

        # --- Validation / integrity logs ---
        st.subheader("Data Integrity Audit")
        if logs:
            critical = [l for l in logs if "CRITICAL" in l or "ERROR" in l]
            warnings = [l for l in logs if l not in critical]
            for l in critical:
                st.error(l)
            for l in warnings:
                st.warning(l)
        else:
            st.success("No integrity issues detected.")

        # --- Market context ---
        market_context = final_state.get("market_context", {})
        if market_context:
            st.subheader("Market Context")
            st.json(market_context)

        # --- Final report ---
        st.subheader("Session Critique")
        st.markdown(critique)

        st.download_button(
            "Download report as Markdown",
            data=critique,
            file_name="post_mortem_report.md",
            mime="text/markdown",
        )
else:
    st.info("Upload a CSV or Excel file of options-trading logs to get started.")
    st.caption("Don't have one handy? Try the file in `sample_data/sample_trades.csv`.")
