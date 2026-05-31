"""Session state for APP-002 Transformation Builder."""
import streamlit as st
import pandas as pd
from .transform_model import TransformJob, TransformStep

_KEY_DF      = "tb_dataframe"
_KEY_JOB     = "tb_job"
_KEY_PREVIEW = "tb_preview"
_KEY_LOG     = "tb_log"


def init_state():
    if _KEY_JOB not in st.session_state:
        st.session_state[_KEY_JOB] = TransformJob()
    if _KEY_DF not in st.session_state:
        st.session_state[_KEY_DF] = None
    if _KEY_PREVIEW not in st.session_state:
        st.session_state[_KEY_PREVIEW] = None
    if _KEY_LOG not in st.session_state:
        st.session_state[_KEY_LOG] = []


def reset_state():
    st.session_state[_KEY_JOB]     = TransformJob()
    st.session_state[_KEY_DF]      = None
    st.session_state[_KEY_PREVIEW] = None
    st.session_state[_KEY_LOG]     = []


def get_df() -> pd.DataFrame:
    return st.session_state.get(_KEY_DF)


def set_df(df: pd.DataFrame):
    st.session_state[_KEY_DF] = df


def get_job() -> TransformJob:
    return st.session_state.get(_KEY_JOB, TransformJob())


def set_job(job: TransformJob):
    st.session_state[_KEY_JOB] = job


def get_preview() -> pd.DataFrame:
    return st.session_state.get(_KEY_PREVIEW)


def set_preview(df: pd.DataFrame):
    st.session_state[_KEY_PREVIEW] = df


def get_log() -> list:
    return st.session_state.get(_KEY_LOG, [])


def set_log(log: list):
    st.session_state[_KEY_LOG] = log


def add_step(step: TransformStep):
    job = get_job()
    job.steps.append(step)
    set_job(job)
    set_preview(None)  # invalidate preview


def remove_step(step_id: str):
    job = get_job()
    job.steps = [s for s in job.steps if s.step_id != step_id]
    set_job(job)
    set_preview(None)


def has_data() -> bool:
    df = get_df()
    return df is not None and len(df) > 0


def has_steps() -> bool:
    return len([s for s in get_job().steps if s.enabled]) > 0


def has_preview() -> bool:
    return get_preview() is not None


def get_working_df() -> pd.DataFrame:
    """Return preview if available, else original."""
    preview = get_preview()
    return preview if preview is not None else get_df()
