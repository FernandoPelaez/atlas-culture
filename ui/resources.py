import pandas as pd
import streamlit as st

from streamlit.errors import StreamlitSecretNotFoundError

from atlas.artifacts import (
    load_model,
    load_monthly,
    load_state_model,
)
from atlas.prediction import Forecaster


@st.cache_data(max_entries=1, show_spinner=False)
def monthly(report: dict) -> pd.DataFrame:
    return load_monthly(report)


@st.cache_resource(max_entries=1, show_spinner=False)
def forecaster(report: dict) -> Forecaster:
    return Forecaster(monthly(report), load_model(report))


@st.cache_resource(max_entries=1, show_spinner=False)
def state_model(report: dict) -> dict:
    return load_state_model(report)


def groq_key() -> str:
    try:
        value = st.secrets.get("GROQ_API_KEY", "")
    except StreamlitSecretNotFoundError:
        return ""

    return value.strip() if isinstance(value, str) else ""
