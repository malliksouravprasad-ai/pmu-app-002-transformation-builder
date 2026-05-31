"""Page 1 — Upload data file."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pandas as pd
import streamlit as st
from engine import init_state, reset_state, set_df, set_job, get_job, TransformJob

st.set_page_config(page_title="Upload — Transformation Builder", page_icon="📤", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## 🔧 Transformation Builder")
    st.caption("APP-002 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    if job.filename:
        st.success(f"**{job.filename}** loaded")
        st.caption(f"{len(get_job().steps)} step(s) defined")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📤 Upload File")
st.caption("Step 1 of 4 — Load the dataset you want to reshape")
st.markdown("---")

col_left, col_right = st.columns([2, 1])
with col_left:
    uploaded = st.file_uploader("Upload data file", type=["csv", "xlsx"])
with col_right:
    job = get_job()
    project_code = st.text_input("Project Code", value=job.project_code or "PMU")

if uploaded is None:
    job = get_job()
    if job.filename:
        st.info(f"**{job.filename}** already loaded — navigate to **Columns** in the sidebar to continue.")
    else:
        st.info("Upload a CSV or XLSX file to begin.")
        with st.expander("💡 Coming from APP-001 Schema Builder?"):
            st.markdown("""
            After profiling your dataset in **APP-001 Schema Builder**, load the
            `transformed.xlsx` or the original file here.

            The **schema.json** produced by APP-001 is used by APP-003 Rule Engine
            and APP-004 Lookup & Mapping Engine — it does not directly load here.
            """)
    st.stop()

try:
    df = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded)
except Exception as e:
    st.error(f"Could not read file: {e}")
    st.stop()

# Auto-save immediately after loading
job = TransformJob(
    project_code=project_code.strip().upper() or "PMU",
    filename=uploaded.name,
    steps=get_job().steps,
)
set_df(df)
set_job(job)

st.success(f"Loaded **{len(df):,} rows** × **{len(df.columns)} columns** from `{uploaded.name}`")

# Column overview
with st.expander("Preview first 10 rows", expanded=True):
    st.dataframe(df.head(10), use_container_width=True)

st.markdown("### Column Summary")
numeric_cols = list(df.select_dtypes(include="number").columns)
text_cols    = list(df.select_dtypes(exclude="number").columns)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Rows",    f"{len(df):,}")
m2.metric("Columns",       len(df.columns))
m3.metric("Numeric Cols",  len(numeric_cols))
m4.metric("Text Cols",     len(text_cols))

summary = pd.DataFrame({
    "Column":     df.columns.tolist(),
    "Type":       [str(df[c].dtype) for c in df.columns],
    "Non-Null":   [df[c].notna().sum() for c in df.columns],
    "Null %":     [round(df[c].isna().mean() * 100, 1) for c in df.columns],
    "Sample":     [str(df[c].dropna().iloc[0]) if df[c].dropna().shape[0] > 0 else "—" for c in df.columns],
})
st.dataframe(summary, use_container_width=True, hide_index=True)

st.markdown("---")
st.success("File loaded. Navigate to **Columns** in the sidebar to continue.")
