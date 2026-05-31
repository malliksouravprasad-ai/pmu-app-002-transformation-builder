"""Page 3 — Row Manager: Filter, Sort, Deduplicate, Remove Blanks."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pandas as pd
import streamlit as st
from engine import (
    init_state, reset_state, has_data,
    get_df, get_job, set_preview,
    add_step, remove_step, get_working_df,
    TransformStep, FILTER_OPS,
    apply_all,
)

st.set_page_config(page_title="Rows — Transformation Builder", page_icon="📊", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## 🔧 Transformation Builder")
    st.caption("APP-002 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    row_steps = [s for s in job.steps if s.op_type in
                 ("filter","sort","remove_duplicates","remove_blanks")]
    st.info(f"**{len(row_steps)}** row step(s)")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📊 Rows")
st.caption("Step 3 of 4 — Filter, sort, and clean rows")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df  = get_df()
job = get_job()

# Use working_df columns (after any column steps already applied)
working_df = get_working_df()
if working_df is None:
    working_df = df
current_cols = list(working_df.columns)
numeric_cols = list(working_df.select_dtypes(include="number").columns)

# Current row count preview
preview_rows = len(working_df)
st.info(f"Working dataset: **{preview_rows:,} rows** × **{len(current_cols)} columns**")

tab1, tab2, tab3, tab4 = st.tabs(["🔍 Filter", "↕️ Sort", "🔑 Remove Duplicates", "🧹 Remove Blanks"])

# ── Filter ────────────────────────────────────────────────────────────────────
with tab1:
    st.markdown("**Keep only rows matching your conditions.**")

    logic = st.radio("Combine conditions with:", options=["AND", "OR"], horizontal=True, key="filter_logic")
    st.caption("AND = row must match ALL conditions  |  OR = row must match ANY condition")

    num_conditions = st.number_input("Number of filter conditions", min_value=1, max_value=5,
                                     value=1, key="filter_n")
    conditions = []
    for i in range(int(num_conditions)):
        c1, c2, c3 = st.columns([2, 2, 2])
        with c1:
            col = st.selectbox(f"Column {i+1}", options=[""] + current_cols, key=f"f_col_{i}")
        with c2:
            op = st.selectbox(f"Condition {i+1}", options=list(FILTER_OPS.keys()),
                              format_func=lambda x: FILTER_OPS.get(x, x), key=f"f_op_{i}")
        with c3:
            needs_value = op not in ("is_blank", "is_not_blank")
            val = st.text_input(f"Value {i+1}", key=f"f_val_{i}",
                                disabled=not needs_value,
                                placeholder="type value…" if needs_value else "—")
        if col:
            conditions.append({"column": col, "op": op, "value": val})

    # Preview estimated rows
    if conditions and st.button("👁 Preview Filter Count", key="prev_filter"):
        from engine.row_ops import apply_filter
        temp_step = TransformStep(op_type="filter", params={"conditions": conditions, "logic": logic})
        result, _ = apply_filter(working_df, temp_step)
        st.info(f"Filter would keep **{len(result):,}** of {len(working_df):,} rows "
                f"({len(working_df) - len(result):,} removed)")

    if st.button("🔍 Add Filter Step", type="primary", use_container_width=True, key="add_filter"):
        valid_conds = [c for c in conditions if c.get("column")]
        if not valid_conds:
            st.error("Set at least one condition with a column selected.")
        else:
            desc_parts = [f'"{c["column"]}" {c["op"].replace("_"," ")} "{c["value"]}"'
                          for c in valid_conds]
            add_step(TransformStep(
                op_type="filter",
                description=f"Filter [{logic}]: {'; '.join(desc_parts)}",
                params={"conditions": valid_conds, "logic": logic},
            ))
            set_preview(None)
            st.success("Filter step added.")
            st.rerun()

# ── Sort ──────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown("**Sort rows by one or more columns.**")

    num_sort = st.number_input("Sort by how many columns?", min_value=1, max_value=4,
                               value=1, key="sort_n")
    sort_by = []
    for i in range(int(num_sort)):
        c1, c2 = st.columns([3, 1])
        with c1:
            col = st.selectbox(f"Sort column {i+1}", options=[""] + current_cols, key=f"s_col_{i}")
        with c2:
            asc = st.selectbox(f"Order {i+1}", options=[True, False],
                               format_func=lambda x: "Ascending ↑" if x else "Descending ↓",
                               key=f"s_asc_{i}")
        if col:
            sort_by.append({"column": col, "ascending": asc})

    if st.button("↕️ Add Sort Step", type="primary", use_container_width=True, key="add_sort"):
        valid_sort = [s for s in sort_by if s.get("column")]
        if not valid_sort:
            st.error("Select at least one sort column.")
        else:
            desc = ", ".join(f'"{s["column"]}" {"↑" if s["ascending"] else "↓"}' for s in valid_sort)
            add_step(TransformStep(
                op_type="sort",
                description=f"Sort by: {desc}",
                params={"sort_by": valid_sort},
            ))
            set_preview(None)
            st.success("Sort step added.")
            st.rerun()

# ── Remove Duplicates ─────────────────────────────────────────────────────────
with tab3:
    st.markdown("**Remove duplicate rows based on key column(s).**")

    c1, c2 = st.columns(2)
    with c1:
        dedup_cols = st.multiselect("Key columns (duplicates are rows where ALL key columns match)",
                                    options=current_cols, key="dedup_cols")
    with c2:
        dedup_keep = st.selectbox("Which duplicate to keep",
                                   options=["first", "last"],
                                   format_func=lambda x: f"Keep {x.title()} occurrence",
                                   key="dedup_keep")

    if dedup_cols:
        dup_count = working_df.duplicated(subset=dedup_cols, keep=False).sum()
        st.info(f"**{dup_count}** rows are involved in duplicates on selected key columns.")

    if st.button("🔑 Add Remove Duplicates Step", type="primary", use_container_width=True, key="add_dedup"):
        if not dedup_cols:
            st.error("Select at least one key column.")
        else:
            add_step(TransformStep(
                op_type="remove_duplicates",
                description=f"Remove duplicates on: {', '.join(dedup_cols)} (keep={dedup_keep})",
                params={"key_cols": dedup_cols, "keep": dedup_keep},
            ))
            set_preview(None)
            st.success("Remove duplicates step added.")
            st.rerun()

# ── Remove Blanks ─────────────────────────────────────────────────────────────
with tab4:
    st.markdown("**Remove rows where selected columns are blank or null.**")

    c1, c2 = st.columns(2)
    with c1:
        blank_cols = st.multiselect("Check these columns for blanks",
                                    options=current_cols, key="blank_cols")
    with c2:
        blank_mode = st.selectbox("Remove row if…",
                                   options=["any", "all"],
                                   format_func=lambda x:
                                       "ANY selected column is blank" if x == "any"
                                       else "ALL selected columns are blank",
                                   key="blank_mode")

    if blank_cols:
        blank_count = working_df[blank_cols].isna().any(axis=1).sum()
        st.info(f"**{blank_count:,}** rows have at least one blank in the selected columns.")

    if st.button("🧹 Add Remove Blanks Step", type="primary", use_container_width=True, key="add_blanks"):
        if not blank_cols:
            st.error("Select at least one column to check.")
        else:
            add_step(TransformStep(
                op_type="remove_blanks",
                description=f"Remove rows with blank [{blank_mode.upper()}]: {', '.join(blank_cols)}",
                params={"columns": blank_cols, "mode": blank_mode},
            ))
            set_preview(None)
            st.success("Remove blanks step added.")
            st.rerun()

# ── Step summary ──────────────────────────────────────────────────────────────
st.markdown("---")
job = get_job()
row_steps = [s for s in job.steps if s.op_type in
             ("filter","sort","remove_duplicates","remove_blanks")]
if row_steps:
    st.markdown(f"### Row Steps Defined ({len(row_steps)})")
    for s in row_steps:
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"- **{s.op_type.replace('_', ' ').title()}** — {s.description}")
        if c2.button("🗑", key=f"del_{s.step_id}"):
            remove_step(s.step_id)
            st.rerun()
