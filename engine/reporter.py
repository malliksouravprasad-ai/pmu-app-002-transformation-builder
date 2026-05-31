"""Output generator for APP-002 Transformation Builder."""
import io
import os
import sys
import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shared import register

_OUT_DIR = os.path.join(_APP_DIR, "outputs")
os.makedirs(_OUT_DIR, exist_ok=True)

_HDR_FILL   = PatternFill("solid", fgColor="1F3864")
_HDR_FONT   = Font(color="FFFFFF", bold=True, size=10)
_TITLE_FONT = Font(size=14, bold=True, color="1F3864")
_LIGHT      = PatternFill("solid", fgColor="D9E1F2")
_GREEN      = PatternFill("solid", fgColor="C6EFCE")
_ORANGE     = PatternFill("solid", fgColor="FFEB9C")


def _hdr(ws, row: int, labels: list, start_col: int = 1):
    for i, lbl in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=lbl)
        c.fill = _HDR_FILL
        c.font = _HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _auto_width(ws, min_w=10, max_w=50):
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max((len(str(c.value or "")) for c in col), default=min_w)
        ws.column_dimensions[col_letter].width = min(max_w, max(min_w, max_len + 2))


def save_transformed(
    df: pd.DataFrame, project_code: str, artifact_id: str
) -> tuple:
    _EXCEL_MAX_ROWS = 1_048_572  # Excel row limit minus header rows
    truncated = len(df) > _EXCEL_MAX_ROWS
    export_df = df.head(_EXCEL_MAX_ROWS) if truncated else df

    # write_only=True streams rows directly to the ZIP without storing cells in memory.
    # This is the only approach that handles 100K+ row files without a MemoryError.
    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Transformed Data")

    ws.freeze_panes = "A5"
    for c_idx, col_name in enumerate(df.columns, start=1):
        col_letter = get_column_letter(c_idx)
        ws.column_dimensions[col_letter].width = min(50, max(10, len(str(col_name)) + 2))

    # Row 1: title
    title = WriteOnlyCell(ws, value=f"Transformed Dataset — {artifact_id}")
    title.font = _TITLE_FONT
    ws.append([title])

    # Row 2: info
    info_text = (f"Generated: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}  |  "
                 f"Rows: {len(export_df):,}  |  Columns: {len(df.columns)}")
    if truncated:
        info_text += f"  |  ⚠ Truncated to {_EXCEL_MAX_ROWS:,} rows (original: {len(df):,})"
    info = WriteOnlyCell(ws, value=info_text)
    info.font = Font(italic=True, color="595959")
    ws.append([info])

    # Row 3: blank spacer
    ws.append([])

    # Row 4: styled header
    header_row = []
    for col_name in df.columns:
        c = WriteOnlyCell(ws, value=str(col_name))
        c.fill = _HDR_FILL
        c.font = _HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        header_row.append(c)
    ws.append(header_row)

    # Data rows: plain lists — no cell objects, no memory accumulation
    for row_vals in export_df.values.tolist():
        ws.append([None if (isinstance(v, float) and v != v) else v for v in row_vals])

    fname = f"{artifact_id}_transformed.xlsx"
    path  = os.path.join(_OUT_DIR, fname)
    buf   = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)
    return path, buf


def save_transformation_log(
    log_entries: list, project_code: str, artifact_id: str
) -> tuple:
    wb = Workbook()
    ws = wb.active
    ws.title = "Transformation Log"

    ws.merge_cells("A1:H1")
    ws["A1"].value = f"Transformation Log — {artifact_id}"
    ws["A1"].font  = _TITLE_FONT

    ws.cell(row=2, column=1,
            value=f"Project: {project_code}  |  "
                  f"Generated: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}  |  "
                  f"Steps applied: {len(log_entries)}").font = Font(italic=True, color="595959")

    cols = ["Step", "Operation", "Description",
            "Rows Before", "Rows After", "Rows Changed",
            "Cols Before", "Cols After"]
    _hdr(ws, 4, cols)
    ws.row_dimensions[4].height = 24

    for r_idx, entry in enumerate(log_entries, start=5):
        ws.cell(row=r_idx, column=1, value=entry.get("Step"))
        ws.cell(row=r_idx, column=2, value=entry.get("Operation"))
        ws.cell(row=r_idx, column=3, value=entry.get("Description"))
        ws.cell(row=r_idx, column=4, value=entry.get("Rows Before"))
        ws.cell(row=r_idx, column=5, value=entry.get("Rows After"))
        changed = entry.get("Rows Changed", 0)
        changed_cell = ws.cell(row=r_idx, column=6, value=changed)
        if changed > 0:
            changed_cell.fill = _ORANGE
        ws.cell(row=r_idx, column=7, value=entry.get("Cols Before"))
        ws.cell(row=r_idx, column=8, value=entry.get("Cols After"))
        if r_idx % 2 == 0:
            for c in [1, 2, 4, 5, 7, 8]:
                ws.cell(row=r_idx, column=c).fill = _LIGHT

    ws.freeze_panes = "A5"
    _auto_width(ws)
    ws.column_dimensions["C"].width = 60

    fname = f"{artifact_id}_transformation_log.xlsx"
    path  = os.path.join(_OUT_DIR, fname)
    buf   = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)
    return path, buf


def register_outputs(artifact_id, project_code, tf_path, log_path) -> None:
    for path, rtype in [(tf_path, "Transformed Dataset"), (log_path, "Transformation Log")]:
        register(
            artifact_id=artifact_id,
            app_id="APP-002",
            project=project_code,
            report_type=rtype,
            output_file=str(path),
            status="Generated",
        )
