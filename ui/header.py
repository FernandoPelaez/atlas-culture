import base64
from pathlib import Path
from collections.abc import Callable

import streamlit as st

ICON_PATH = Path(__file__).resolve().parents[1] / "assets" / "icons" / "museum.svg"

MAIN_NAVIGATION = {
    "analysis": "Análisis",
    "records": "Registros",
    "prediction": "Predicción",
}

HOME_NAVIGATION = {
    "welcome": "Bienvenida",
    "about": "Acerca de",
}

NAVIGATION = {
    **MAIN_NAVIGATION,
    **HOME_NAVIGATION,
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


def _navigate_home(
    screen: str,
    on_navigate: Callable[[str], None],
) -> None:
    # Cierra el submenú después de seleccionar una pantalla.
    st.session_state["navigation_home"] = False
    on_navigate(screen)


def _render_home_menu(
    active: str,
    on_navigate: Callable[[str], None],
) -> None:
    with st.popover(
        "Inicio",
        key="navigation_home",
        type="primary" if active in HOME_NAVIGATION else "secondary",
        width="content",
        on_change="rerun",
    ):
        for screen, label in HOME_NAVIGATION.items():
            st.button(
                label,
                key=f"navigation_{screen}",
                type="primary" if screen == active else "secondary",
                width="stretch",
                on_click=_navigate_home,
                args=(screen, on_navigate),
            )


def render(active: str, on_navigate: Callable[[str], None]) -> None:
    with st.container(
        key="platform_header",
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        with st.container(width="content"):
            _render_brand()

        with st.container(
            key="platform_navigation",
            horizontal=True,
            width="content",
        ):
            for screen, label in MAIN_NAVIGATION.items():
                st.button(
                    label,
                    key=f"navigation_{screen}",
                    type="primary" if screen == active else "secondary",
                    width="content",
                    on_click=on_navigate,
                    args=(screen,),
                )

            _render_home_menu(active, on_navigate)