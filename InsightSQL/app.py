"""Streamlit frontend for InsightSQL AI."""

from __future__ import annotations

import json

import streamlit as st

from agents.orchestrator import InsightSQLOrchestrator
from utils.db import DatabaseClient
from utils.sample_db import SampleDatabaseClient


st.set_page_config(page_title="InsightSQL AI", page_icon="🔍", layout="wide")


DATASET_TABLES: dict[str, set[str]] = {
    "🎵 Spotify Music Analytics": {"artists", "genres", "tracks"},
    "🎓 Placement Analytics": {"students", "companies", "placements", "raw_hf_placement_records"},
}


def create_orchestrator(dataset_choice: str) -> InsightSQLOrchestrator:
    """Create a fresh orchestrator that reads table schema filtered to the selected dataset."""
    try:
        db_client = DatabaseClient()
    except Exception:
        db_client = SampleDatabaseClient()

    full_schema = db_client.get_schema_metadata()
    allowed = DATASET_TABLES.get(dataset_choice, set())
    filtered_schema = {
        name: info for name, info in full_schema.items()
        if name in allowed
    }
    return InsightSQLOrchestrator(db_client=db_client, schema_metadata=filtered_schema)


# ---------------------------------------------------------------------------
# Sample questions per dataset
# ---------------------------------------------------------------------------
SAMPLE_QUESTIONS: dict[str, list[str]] = {
    "🎵 Spotify Music Analytics": [
        "What are the top 5 most popular genres by average track popularity?",
        "Which artist has the most tracks in the database?",
        "Show me the average danceability and energy by genre",
        "What are the top 10 most popular tracks?",
        "Which genre has the highest average tempo?",
        "List all genres in the database",
        "How many tracks are explicit vs non-explicit?",
        "Which artists have tracks with popularity above 80?",
    ],
    "🎓 Placement Analytics": [
        "Which branch had the highest average placement package in 2025?",
        "Top 10 recruiters in 2025",
        "Students with CGPA above 8 and package above 10L",
        "What all companies are in placements?",
        "Which company hired most students?",
        "Compare CSE and ECE placements",
        "Show me the total number of students placed per year",
        "Average package by branch",
    ],
}

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("🔍 InsightSQL AI")
st.caption("Natural-language analytics over PostgreSQL — powered by Gemini and a multi-agent SQL pipeline.")

# ---------------------------------------------------------------------------
# Dataset selector + sample questions
# ---------------------------------------------------------------------------

# Track which dataset was previously selected so we can detect changes.
if "prev_dataset" not in st.session_state:
    st.session_state.prev_dataset = list(SAMPLE_QUESTIONS.keys())[0]
if "prev_sample" not in st.session_state:
    st.session_state.prev_sample = SAMPLE_QUESTIONS[st.session_state.prev_dataset][0]

col_dataset, col_question = st.columns([1, 2])

with col_dataset:
    dataset_choice = st.selectbox(
        "Choose a dataset",
        list(SAMPLE_QUESTIONS.keys()),
        help="Pick a dataset domain to see sample questions, or type your own.",
    )

with col_question:
    sample = st.selectbox(
        "Sample questions",
        SAMPLE_QUESTIONS[dataset_choice],
        help="Select a sample or type a custom question below.",
    )

# When the dropdown changes, update the question automatically.
if dataset_choice != st.session_state.prev_dataset or sample != st.session_state.prev_sample:
    st.session_state.question_text = sample
    st.session_state.prev_dataset = dataset_choice
    st.session_state.prev_sample = sample

# Initialize question text on first run.
if "question_text" not in st.session_state:
    st.session_state.question_text = sample

question = st.text_input(
    "Ask a data question",
    value=st.session_state.question_text,
    key="question_input",
    placeholder="Type your question here…",
)

# Keep session state in sync with what user typed.
st.session_state.question_text = question

run_clicked = st.button("⚡ Analyze", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Run analysis
# ---------------------------------------------------------------------------
if run_clicked and question.strip():
    try:
        with st.spinner("Running schema → planner → SQL → validator → correction → DB → chart → insight → recommendation agents…"):
            # Create a fresh orchestrator every time so it reads the latest schema
            # (both placement AND spotify tables).
            orchestrator = create_orchestrator(dataset_choice)
            response = orchestrator.analyze(question.strip())

        if isinstance(orchestrator.db_client, SampleDatabaseClient):
            st.warning(
                "PostgreSQL is not reachable on the configured DATABASE_URL, so this run used in-memory sample data."
            )

        m = response.metrics

        analysis_tab, data_tab, technical_tab, metrics_tab, tokenizer_tab = st.tabs(
            ["📊 Analysis", "📋 Data Being Analyzed", "⚙️ Technical Details", "⏱️ Performance Metrics", "🪙 Tokenizer"]
        )

        with analysis_tab:
            st.subheader("Question")
            st.write(response.result.question)

            st.subheader("💻 Generated SQL Query")
            st.code(response.result.sql, language="sql")

            st.subheader("Query Results")
            st.dataframe(response.dataframe, use_container_width=True)

            if response.figure is not None:
                st.subheader("Visualization")
                st.plotly_chart(response.figure, use_container_width=True)

            st.subheader("Business Insight")
            st.success(response.result.insight)

            if response.result.recommendation:
                rec = response.result.recommendation
                st.subheader("📋 Analysis & Recommendations")

                st.markdown(f"**🔍 Key Finding:** {rec.finding}")

                if rec.reasons:
                    st.markdown("**❓ Why This Happened:**")
                    for reason in rec.reasons:
                        st.markdown(f"- {reason}")

                if rec.actions:
                    st.markdown("**✅ Recommended Actions:**")
                    for action in rec.actions:
                        st.markdown(f"- {action}")

                if rec.follow_ups:
                    st.markdown("**💡 Explore Next:**")
                    for follow_up in rec.follow_ups:
                        st.info(f"{follow_up}")

        with data_tab:
            st.subheader("Source Tables Used")
            st.caption("Preview the tables selected by the planning agent for this question.")
            for table_name in response.result.plan.tables:
                with st.expander(f"📄 {table_name}", expanded=True):
                    table_data = orchestrator.db_client.read_table(table_name)
                    st.dataframe(table_data, use_container_width=True)

            st.subheader("Analyzed Result Set")
            st.caption("This is the final dataset produced by the generated SQL.")
            st.dataframe(response.dataframe, use_container_width=True)

        with technical_tab:
            plan_col, sql_col = st.columns([1, 1])
            with plan_col:
                st.subheader("Query Plan")
                st.json(response.result.plan.to_dict())
            with sql_col:
                st.subheader("Generated SQL")
                st.code(response.result.sql, language="sql")
                st.subheader("Validation")
                st.json(
                    {
                        "valid": response.result.validation.valid,
                        "errors": response.result.validation.errors,
                        "categories": response.result.validation.categories,
                    }
                )

            with st.expander("Raw response"):
                st.code(
                    json.dumps(
                        {
                            "question": response.result.question,
                            "plan": response.result.plan.to_dict(),
                            "sql": response.result.sql,
                            "rows": response.result.rows,
                            "insight": response.result.insight,
                            "recommendation": response.result.recommendation.to_dict() if response.result.recommendation else None,
                        },
                        indent=2,
                        default=str,
                    ),
                    language="json",
                )

        with metrics_tab:
            m = response.metrics

            # Header with total time, LLM info, and token counts
            header_col1, header_col2, header_col3, header_col4, header_col5 = st.columns(5)
            with header_col1:
                st.metric("⏱️ Total Pipeline Time", f"{m.total_ms / 1000:.2f}s")
            with header_col2:
                st.metric("🤖 LLM Provider", m.llm_provider.upper())
            with header_col3:
                st.metric("🧠 Model", m.llm_model)
            with header_col4:
                st.metric("📥 Input Tokens", f"{m.input_tokens:,}")
            with header_col5:
                st.metric("📤 Output Tokens", f"{m.output_tokens:,}")

            st.divider()

            # Per-agent timing breakdown
            st.subheader("Per-Agent Timing Breakdown")

            agent_timings = [
                ("🗂️ Schema Agent", m.schema_ms, "Identifies relevant tables"),
                ("📋 Planner Agent", m.planner_ms, "Creates query plan (LLM call)"),
                ("🛠️ SQL Generation", m.sql_generation_ms, "Generates SQL query (LLM call)"),
                ("✅ Validation Agent", m.validation_ms, "Validates SQL correctness"),
                ("🔧 Correction Agent", m.correction_ms, "Fixes invalid SQL (if needed)"),
                ("🗄️ DB Execution", m.db_execution_ms, "Runs SQL on PostgreSQL"),
                ("📊 Visualization", m.visualization_ms, "Generates chart"),
                ("💡 Insight Agent", m.insight_ms, "Generates business insight (LLM call)"),
                ("📌 Recommendation", m.recommendation_ms, "Generates recommendations (LLM call)"),
            ]

            # Find the slowest step for highlighting
            max_time = max(t[1] for t in agent_timings) if agent_timings else 1

            for name, time_ms, description in agent_timings:
                if time_ms == 0 and name == "🔧 Correction Agent":
                    continue  # Skip correction if it wasn't needed

                col1, col2, col3 = st.columns([2, 4, 1])
                with col1:
                    st.write(f"**{name}**")
                with col2:
                    # Progress bar showing relative time
                    progress = min(time_ms / max_time, 1.0) if max_time > 0 else 0
                    st.progress(progress, text=description)
                with col3:
                    if time_ms >= 1000:
                        st.write(f"**{time_ms / 1000:.2f}s**")
                    else:
                        st.write(f"**{time_ms:.0f}ms**")

            st.divider()

            # Summary insights about performance
            st.subheader("Performance Summary")

            llm_time = m.planner_ms + m.sql_generation_ms + m.insight_ms + m.recommendation_ms + m.correction_ms
            non_llm_time = m.schema_ms + m.validation_ms + m.db_execution_ms + m.visualization_ms
            llm_pct = (llm_time / m.total_ms * 100) if m.total_ms > 0 else 0

            sum_col1, sum_col2, sum_col3, sum_col4 = st.columns(4)
            with sum_col1:
                st.metric("LLM Calls Time", f"{llm_time / 1000:.2f}s")
            with sum_col2:
                st.metric("Non-LLM Time", f"{non_llm_time / 1000:.2f}s")
            with sum_col3:
                st.metric("LLM % of Total", f"{llm_pct:.0f}%")
            with sum_col4:
                st.metric("DB Query Time", f"{m.db_execution_ms:.0f}ms")

            if llm_pct > 80:
                st.info("💡 **Most time is spent on LLM calls.** The API response time depends on the provider's server load and your network latency. Consider using a faster model or a paid API tier for better performance.")
            elif m.db_execution_ms > 2000:
                st.info("💡 **Database query is slow.** Consider adding indexes to frequently queried columns or optimizing the generated SQL.")

        with tokenizer_tab:
            st.subheader("🪙 Query Tokenizer")
            st.write("Tokenize any natural language query or the current user question below.")

            # Let the user input text to tokenize, defaulting to the current question
            tokenizer_input = st.text_input(
                "Text to tokenize",
                value=question.strip(),
                key="tokenizer_input_text"
            )

            if tokenizer_input:
                import re
                tokens = re.findall(r"\w+|[^\w\s]", tokenizer_input)

                # Visualizing the tokens:
                # Alternating pastel colors for high visual appeal
                colors = [
                    "#E8F0FE", "#E6F4EA", "#FCE8E6", "#FEF7E0", "#F3E8FD", "#EAF0F6"
                ]
                text_colors = [
                    "#1A73E8", "#137333", "#C5221F", "#B06000", "#8430CE", "#5F6368"
                ]

                html_tokens = []
                for i, token in enumerate(tokens):
                    bg_color = colors[i % len(colors)]
                    text_color = text_colors[i % len(text_colors)]
                    # Escape HTML characters to prevent XSS/rendering issues
                    escaped_token = token.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "&nbsp;")
                    html_tokens.append(
                        f'<span style="background-color: {bg_color}; color: {text_color}; '
                        f'padding: 4px 8px; margin: 4px; border-radius: 6px; display: inline-block; '
                        f'font-family: monospace; font-size: 14px; font-weight: 500; border: 1px solid {text_color}40;">'
                        f'{escaped_token}'
                        f'</span>'
                    )

                st.markdown(
                    f'<div style="background-color: #F8F9FA; padding: 20px; border-radius: 12px; border: 1px solid #DADCE0; margin-bottom: 20px; line-height: 2.2;">'
                    f'{"".join(html_tokens)}'
                    f'</div>',
                    unsafe_allow_html=True
                )

                # Show token counts
                col_t1, col_t2 = st.columns(2)
                with col_t1:
                    st.metric("Token Count (Regex)", len(tokens))
                with col_t2:
                    st.metric("Character Count", len(tokenizer_input))

                # Display detailed table of tokens
                st.subheader("Token Details")
                token_details = []
                for i, token in enumerate(tokens):
                    token_details.append({
                        "Index": i,
                        "Token": token,
                        "Type": "Punctuation/Special" if not token.isalnum() else "Alphanumeric",
                        "Length": len(token)
                    })
                import pandas as pd
                st.dataframe(pd.DataFrame(token_details), use_container_width=True)

            st.divider()

            # Show the LLM API token counts for the query run
            st.subheader("🪙 LLM Pipeline Token Usage")
            st.markdown(
                "This run used input and output tokens across the entire multi-agent pipeline "
                "(Schema Selection, Query Planning, SQL Generation, Correction, Insight, and Recommendation)."
            )

            tok_col1, tok_col2, tok_col3 = st.columns(3)
            with tok_col1:
                st.metric("📥 Input Tokens (Prompt)", f"{m.input_tokens:,}")
            with tok_col2:
                st.metric("📤 Output Tokens (Completion)", f"{m.output_tokens:,}")
            with tok_col3:
                st.metric("Total API Tokens", f"{m.input_tokens + m.output_tokens:,}")


    except Exception as exc:
        st.error("InsightSQL AI could not complete the analysis.")
        st.exception(exc)
else:
    st.info("Select a dataset, pick or type a question, and click **⚡ Analyze**.")

