"""Page 4 — Apply all steps and generate outputs."""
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
    get_df, get_job, set_job, get_preview, set_preview, set_log, get_log,
    apply_all,
    save_transformed, save_transformation_log, register_outputs,
)
from shared import generate_id

st.set_page_config(page_title="Generate — Transformation Builder", page_icon="📥", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## 🔧 Transformation Builder")
    st.caption("APP-002 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    total_steps = len([s for s in job.steps if s.enabled])
    st.info(f"**{total_steps}** step(s) defined")
    preview = get_preview()
    if preview is not None:
        st.success(f"Preview: **{len(preview):,} rows** × **{len(preview.columns)} cols**")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📥 Generate Output")
st.caption("Step 4 of 4 — Apply transformations and download outputs")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df  = get_df()
job = get_job()
project_code = job.project_code or "PMU"

artifact_id = job.artifact_id or generate_id(project_code, "TRF")
job.artifact_id = artifact_id
set_job(job)

# ── Transformation pipeline summary ──────────────────────────────────────────
enabled_steps = [s for s in job.steps if s.enabled]

st.markdown("### Transformation Pipeline")
if not enabled_steps:
    st.warning("No transformation steps defined. Go to **Columns** or **Rows** to add steps.")
else:
    for i, step in enumerate(enabled_steps, start=1):
        st.markdown(f"**{i}.** `{step.op_type.replace('_', ' ').title()}` — {step.description}")

st.markdown("---")

# ── Apply and preview ─────────────────────────────────────────────────────────
col_apply, col_gen = st.columns([1, 1])

with col_apply:
    if st.button("▶ Apply All & Preview", type="primary", use_container_width=True):
        if not enabled_steps:
            st.warning("No steps to apply.")
        else:
            with st.spinner(f"Applying {len(enabled_steps)} step(s)…"):
                result_df, log = apply_all(df, enabled_steps)
            set_preview(result_df)
            set_log(log)
            st.success(f"Done. {len(df):,} → {len(result_df):,} rows · "
                       f"{len(df.columns)} → {len(result_df.columns)} columns")
            st.rerun()

preview = get_preview()
log     = get_log()

if preview is not None:
    # Before / After metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rows Before",   f"{len(df):,}")
    m2.metric("Rows After",    f"{len(preview):,}", delta=f"{len(preview)-len(df):,}")
    m3.metric("Cols Before",   len(df.columns))
    m4.metric("Cols After",    len(preview.columns), delta=len(preview.columns)-len(df.columns))

    # Log table
    if log:
        st.markdown("#### Step Log")
        st.dataframe(pd.DataFrame(log), use_container_width=True, hide_index=True)

    # Preview
    with st.expander("Preview transformed data (first 20 rows)", expanded=True):
        st.dataframe(preview.head(20), use_container_width=True)

    st.markdown("---")

    # ── Generate outputs ──────────────────────────────────────────────────────
    st.markdown("### Generate Files")
    b1, b2 = st.columns(2)

    with b1:
        if st.button("📊 Generate transformed.xlsx", use_container_width=True, type="primary"):
            with st.spinner("Building workbook…"):
                path, buf = save_transformed(preview, project_code, artifact_id)
            st.download_button("⬇ Download transformed.xlsx", buf,
                file_name=os.path.basename(str(path)),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True)
            st.success(os.path.basename(str(path)))

    with b2:
        if st.button("📋 Generate transformation_log.xlsx", use_container_width=True, type="primary"):
            with st.spinner("Building log…"):
                path, buf = save_transformation_log(log, project_code, artifact_id)
            st.download_button("⬇ Download transformation_log.xlsx", buf,
                file_name=os.path.basename(str(path)),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True)
            st.success(os.path.basename(str(path)))

    st.markdown("---")
    if st.button("📦 Generate All Outputs", use_container_width=True):
        with st.spinner("Generating all outputs…"):
            tf_path, tf_buf   = save_transformed(preview, project_code, artifact_id)
            log_path, log_buf = save_transformation_log(log, project_code, artifact_id)
            register_outputs(artifact_id, project_code, tf_path, log_path)

        st.success(f"All outputs generated! Artifact ID: **{artifact_id}**")
        st.info(f"Saved to `PMU_Tools/outputs/APP-002_Transformation_Builder/`  |  Registry updated.")

        d1, d2 = st.columns(2)
        with d1:
            st.download_button("⬇ transformed.xlsx", tf_buf,
                file_name=os.path.basename(str(tf_path)),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True, type="primary")
        with d2:
            st.download_button("⬇ transformation_log.xlsx", log_buf,
                file_name=os.path.basename(str(log_path)),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True, type="primary")

elif not enabled_steps:
    st.info("Define transformation steps on the **Columns** and **Rows** pages, then return here to generate.")
else:
    st.info("Click **Apply All & Preview** to see the transformation result before downloading.")
