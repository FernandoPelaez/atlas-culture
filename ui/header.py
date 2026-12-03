import base64
from pathlib import Path
from collections.abc import Callable

import streamlit as st

ICON_PATH = Path(__file__).resolve().parents[1] / "assets" / "icons" / "museum.svg"

NAVIGATION = {
    "analysis": "Análisis",
    "records": "Registros",
    "prediction": "Predicción",
    "welcome": "Inicio",
}


def _render_brand() -> None:
    icon = base64.b64encode(ICON_PATH.read_bytes()).decode("ascii")

    st.html(
        f"""
        <div class="platform-brand">
            <img src="data:image/svg+xml;base64,{icon}"
                 alt="" style="filter: brightness(0) invert(1);">
            <span>Atlas Culture</span>
        </div>
        """
    )


def render(active: str, on_navigate: Callable[[str], None]) -> None:
    with st.container(key="platform_header", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        with st.container(width="content"):
            _render_brand()

        with st.container(key="platform_navigation", horizontal=True, width="content"):
            for screen, label in NAVIGATION.items():
                # Resalta la pantalla activa sin duplicar la lógica de navegación.
                st.button(
                    label,
                    key=f"navigation_{screen}",
                    type="primary" if screen == active else "secondary",
                    width="content",
                    on_click=on_navigate,
                    args=(screen,),
                )