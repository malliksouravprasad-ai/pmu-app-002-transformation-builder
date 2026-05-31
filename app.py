"""APP-002 Transformation Builder — entry point."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.abspath(__file__))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
from engine import init_state

st.set_page_config(
    page_title="Transformation Builder — OSEPA PMU Tools",
    page_icon="🔧",
    layout="wide",
)
init_state()

st.markdown("# 🔧 Transformation Builder")
st.markdown("**APP-002 · OSEPA PMU Tool Suite**")
st.markdown("---")

st.markdown("""
### What this tool does

Reshape any dataset — rename, reorder, merge, split, filter, and sort — without
writing a single formula or line of code.

Every change is recorded in a step-by-step transformation log so the full
audit trail is preserved.

---

### Workflow

| Step | Page | What you do |
|------|------|-------------|
| 1 | **Upload** | Load your CSV or XLSX file |
| 2 | **Columns** | Rename, reorder, merge, split, format, or create columns |
| 3 | **Rows** | Filter, sort, remove duplicates, remove blanks |
| 4 | **Generate** | Preview result, download transformed.xlsx + transformation_log.xlsx |

---

### Outputs

| File | Contents |
|------|----------|
| **transformed.xlsx** | Clean, reshaped dataset — ready for the next app |
| **transformation_log.xlsx** | Every step with before/after row and column counts |
""")

st.info("👈 Use the sidebar to navigate between steps.")
