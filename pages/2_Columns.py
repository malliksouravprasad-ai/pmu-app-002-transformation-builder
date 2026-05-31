"""Page 2 — Column Manager and Column Transformer."""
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
    init_state, reset_state, has_data, has_steps,
    get_df, get_job, set_preview,
    add_step, remove_step, get_working_df,
    TransformStep, FORMAT_TYPES, MATH_OPS,
    apply_all,
)

st.set_page_config(page_title="Columns — Transformation Builder", page_icon="📋", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## 🔧 Transformation Builder")
    st.caption("APP-002 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    col_steps = [s for s in job.steps if s.op_type in
                 ("rename","reorder","delete","merge_columns","split_column","format_column","create_column")]
    st.info(f"**{len(col_steps)}** column step(s)")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📋 Columns")
st.caption("Step 2 of 4 — Manage and transform columns")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df  = get_df()
job = get_job()

# Current working columns (after applying existing column steps)
working_df = get_working_df()
if working_df is None:
    working_df = df
current_cols = list(working_df.columns)
numeric_cols = list(working_df.select_dtypes(include="number").columns)

# ── Section 1: Column Manager ─────────────────────────────────────────────────
st.markdown("## Column Manager")
st.caption("Rename, reorder, and remove columns. Edit the table and click **Apply Column Manager**.")

col_df = pd.DataFrame({
    "Order":   list(range(1, len(current_cols) + 1)),
    "Column":  current_cols,
    "New Name": current_cols,
    "Include": [True] * len(current_cols),
})

edited = st.data_editor(
    col_df,
    column_config={
        "Order":    st.column_config.NumberColumn("Order", min_value=1, max_value=len(current_cols), step=1),
        "Column":   st.column_config.TextColumn("Original Column", disabled=True),
        "New Name": st.column_config.TextColumn("New Name (rename here)"),
        "Include":  st.column_config.CheckboxColumn("Include in Output"),
    },
    hide_index=True,
    use_container_width=True,
    key="col_manager_editor",
)

if st.button("✅ Apply Column Manager", use_container_width=True):
    # Sort by Order → reorder
    sorted_edited = edited.sort_values("Order").reset_index(drop=True)
    included = sorted_edited[sorted_edited["Include"]]
    excluded = sorted_edited[~sorted_edited["Include"]]

    steps_added = 0

    # Rename step
    renames = {
        row["Column"]: row["New Name"]
        for _, row in included.iterrows()
        if row["New Name"] != row["Column"] and row["New Name"].strip()
    }
    if renames:
        add_step(TransformStep(
            op_type="rename",
            description=f"Rename {len(renames)} column(s)",
            params={"renames": renames},
        ))
        steps_added += 1

    # Reorder step
    new_order = included["Column"].tolist()
    if new_order != current_cols[:len(new_order)]:
        add_step(TransformStep(
            op_type="reorder",
            description=f"Reorder to: {', '.join(new_order[:5])}{'…' if len(new_order) > 5 else ''}",
            params={"order": new_order},
        ))
        steps_added += 1

    # Delete step
    to_delete = excluded["Column"].tolist()
    if to_delete:
        add_step(TransformStep(
            op_type="delete",
            description=f"Delete: {', '.join(to_delete)}",
            params={"columns": to_delete},
        ))
        steps_added += 1

    set_preview(None)
    if steps_added:
        st.success(f"Added {steps_added} step(s) to the transformation pipeline.")
        st.rerun()
    else:
        st.info("No changes detected.")

st.markdown("---")

# ── Section 2: Column Transformer ────────────────────────────────────────────
st.markdown("## Column Transformer")
st.caption("Merge, split, format, or create columns.")

tab1, tab2, tab3, tab4 = st.tabs(["🔗 Merge Columns", "✂️ Split Column", "🎨 Format Column", "➕ Create Column"])

# ── Tab: Merge ────────────────────────────────────────────────────────────────
with tab1:
    st.markdown("**Combine two or more columns into one.**")
    c1, c2 = st.columns(2)
    with c1:
        merge_src  = st.multiselect("Source columns (in merge order)", options=current_cols, key="merge_src")
        merge_sep  = st.text_input("Separator", value=" ", key="merge_sep",
                                   help="e.g. space, hyphen, comma, empty string")
    with c2:
        merge_name = st.text_input("New column name", value="Merged Column", key="merge_name")
        merge_drop = st.checkbox("Remove source columns after merge", value=False, key="merge_drop")
        st.caption(f"Preview: `{'<SEP>'.join(merge_src[:3])}`".replace("<SEP>", merge_sep or " "))

    if st.button("🔗 Add Merge Step", key="add_merge", use_container_width=True):
        if len(merge_src) < 2:
            st.error("Select at least 2 source columns.")
        elif not merge_name.strip():
            st.error("New column name is required.")
        else:
            add_step(TransformStep(
                op_type="merge_columns",
                description=f"Merge {', '.join(merge_src)} → \"{merge_name}\"",
                params={
                    "source_cols": merge_src,
                    "separator": merge_sep,
                    "new_col_name": merge_name.strip(),
                    "drop_sources": merge_drop,
                },
            ))
            st.success("Merge step added.")
            st.rerun()

# ── Tab: Split ────────────────────────────────────────────────────────────────
with tab2:
    st.markdown("**Split one column into multiple columns using a delimiter.**")
    c1, c2 = st.columns(2)
    with c1:
        split_src  = st.selectbox("Source column", options=[""] + current_cols, key="split_src")
        split_delim = st.text_input("Delimiter", value=" ", key="split_delim")
        split_max  = st.number_input("Max splits (0 = unlimited)", value=0, min_value=0, key="split_max")
    with c2:
        split_names = st.text_input("New column names (comma-separated)",
                                    placeholder="e.g. First Name, Last Name", key="split_names")
        split_drop  = st.checkbox("Remove source column after split", value=False, key="split_drop")

    # Live preview
    if split_src:
        names_preview = [n.strip() for n in split_names.split(",") if n.strip()] if split_names else []
        max_sp = int(split_max) if split_max > 0 else -1
        try:
            sample = working_df[split_src].head(5).astype(str)
            split_preview = sample.str.split(split_delim, n=max_sp, expand=True, regex=False)
            preview_cols = {split_src: sample}
            if names_preview:
                for i, n in enumerate(names_preview):
                    if i < split_preview.shape[1]:
                        preview_cols[n] = split_preview[i].fillna("").str.strip()
                    else:
                        preview_cols[n] = ""
            else:
                for i in range(split_preview.shape[1]):
                    preview_cols[f"Part {i+1}"] = split_preview[i].fillna("").str.strip()
            st.caption("**Preview** (first 5 rows):")
            st.dataframe(pd.DataFrame(preview_cols), use_container_width=True, hide_index=True)
            if split_preview.shape[1] == 1:
                st.warning(f"Delimiter **'{split_delim}'** was not found in the column values — all rows will remain unsplit.")
        except Exception as e:
            st.warning(f"Preview error: {e}")

    if st.button("✂️ Add Split Step", key="add_split", use_container_width=True):
        names = [n.strip() for n in split_names.split(",") if n.strip()]
        if not split_src:
            st.error("Select a source column.")
        elif not names:
            st.error("Specify at least one output column name.")
        else:
            add_step(TransformStep(
                op_type="split_column",
                description=f"Split \"{split_src}\" on \"{split_delim}\" → {', '.join(names)}",
                params={
                    "source_col": split_src,
                    "delimiter": split_delim,
                    "new_col_names": names,
                    "max_splits": int(split_max) if split_max > 0 else -1,
                    "drop_source": split_drop,
                },
            ))
            st.success("Split step added.")
            st.rerun()

# ── Tab: Format ───────────────────────────────────────────────────────────────
with tab3:
    st.markdown("**Apply formatting to a column's values.**")
    c1, c2 = st.columns(2)
    with c1:
        fmt_col  = st.selectbox("Column to format", options=[""] + current_cols, key="fmt_col")
        fmt_type = st.selectbox("Format type", options=list(FORMAT_TYPES.keys()),
                                format_func=lambda x: FORMAT_TYPES.get(x, x), key="fmt_type")

    with c2:
        fmt_params = {}
        if fmt_type == "prefix_suffix":
            fmt_params["prefix"] = st.text_input("Prefix", key="fmt_prefix")
            fmt_params["suffix"] = st.text_input("Suffix", key="fmt_suffix")
        elif fmt_type == "round_numeric":
            fmt_params["decimals"] = st.number_input("Decimal places", value=0, min_value=0, key="fmt_dec")
        elif fmt_type == "to_percentage":
            fmt_params["decimals"] = st.number_input("Decimal places", value=1, min_value=0, key="fmt_pct_dec")
        elif fmt_type == "date_reformat":
            fmt_params["date_input_format"]  = st.text_input("Input format",  value="%d/%m/%Y", key="fmt_in")
            fmt_params["date_output_format"] = st.text_input("Output format", value="%d %b %Y", key="fmt_out")
            st.caption("e.g. %d/%m/%Y = 01/06/2025 → %d %b %Y = 01 Jun 2025")

    if st.button("🎨 Add Format Step", key="add_fmt", use_container_width=True):
        if not fmt_col:
            st.error("Select a column.")
        else:
            params = {"column": fmt_col, "format_type": fmt_type, **fmt_params}
            add_step(TransformStep(
                op_type="format_column",
                description=f"Format \"{fmt_col}\": {FORMAT_TYPES.get(fmt_type, fmt_type)}",
                params=params,
            ))
            st.success("Format step added.")
            st.rerun()

# ── Tab: Create ───────────────────────────────────────────────────────────────
with tab4:
    st.markdown("**Add a new column from a constant, copy, or calculation.**")
    c1, c2 = st.columns(2)
    with c1:
        new_col_name   = st.text_input("New column name", placeholder="e.g. Achievement %", key="new_col_name")
        creation_type  = st.selectbox("Creation method",
                                      options=["constant", "copy", "math"],
                                      format_func=lambda x: {
                                          "constant": "Constant value",
                                          "copy": "Copy from another column",
                                          "math": "Calculate from two columns",
                                      }.get(x, x), key="ctype")
    with c2:
        create_params = {}
        if creation_type == "constant":
            create_params["value"] = st.text_input("Constant value", key="const_val")
        elif creation_type == "copy":
            create_params["source_col"] = st.selectbox("Copy from column",
                                                        options=[""] + current_cols, key="copy_src")
        elif creation_type == "math":
            create_params["col_a"] = st.selectbox("Column A", options=[""] + numeric_cols, key="math_a")
            create_params["col_b"] = st.selectbox("Column B", options=[""] + numeric_cols, key="math_b")
            create_params["op"]    = st.selectbox("Operation",
                                                   options=list(MATH_OPS.keys()),
                                                   format_func=lambda x: MATH_OPS.get(x, x), key="math_op")

    if st.button("➕ Add Create Step", key="add_create", use_container_width=True):
        if not new_col_name.strip():
            st.error("New column name is required.")
        else:
            params = {"new_col_name": new_col_name.strip(),
                      "creation_type": creation_type, **create_params}
            add_step(TransformStep(
                op_type="create_column",
                description=f"Create \"{new_col_name.strip()}\": {creation_type}",
                params=params,
            ))
            st.success("Create step added.")
            st.rerun()

# ── Step summary ──────────────────────────────────────────────────────────────
st.markdown("---")
job = get_job()
col_steps = [s for s in job.steps if s.op_type in
             ("rename","reorder","delete","merge_columns","split_column","format_column","create_column")]
if col_steps:
    st.markdown(f"### Column Steps Defined ({len(col_steps)})")
    for s in col_steps:
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"- **{s.op_type.replace('_', ' ').title()}** — {s.description}")
        if c2.button("🗑", key=f"del_{s.step_id}"):
            remove_step(s.step_id)
            st.rerun()
