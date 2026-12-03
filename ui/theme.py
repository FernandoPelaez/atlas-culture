from pathlib import Path

import streamlit as st

STYLES_DIR = Path(__file__).resolve().parent / "styles"


def apply_theme(page: str | None = None) -> None:
    # Aplica los estilos generales y específicos de cada pantalla.
    st.html(STYLES_DIR / "base.css")

    if page:
        st.html(STYLES_DIR / f"{page}.css")