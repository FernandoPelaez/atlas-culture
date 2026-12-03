import streamlit as st

from atlas.artifacts import ArtifactError, read_report
from ui import about, dashboard, header, historical, predictions, welcome
from ui.resources import monthly
from ui.theme import apply_theme

PLATFORM_PAGES = {
    "analysis": dashboard.render,
    "records": historical.render,
    "prediction": predictions.render,
    "about": about.render,
}


def _navigate(screen: str) -> None:
    st.session_state["public_screen"] = screen


def _render_platform(screen: str) -> None:
    apply_theme("platform")

    with st.container(key="platform_page", gap=None):
        header.render(active=screen, on_navigate=_navigate)

        with st.container(key="platform_content"):
            try:
                PLATFORM_PAGES[screen]()
            except ArtifactError as exc:
                st.error(str(exc))


def run() -> None:
    screen = st.session_state.get("public_screen", "welcome")

    # Mantiene la compatibilidad con la navegación anterior.
    if screen == "platform":
        screen = "analysis"
    elif screen not in header.NAVIGATION:
        screen = "welcome"

    _navigate(screen)

    title = "Bienvenida" if screen == "welcome" else header.NAVIGATION[screen]

    st.set_page_config(
        page_title=f"{title} · Atlas Culture",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    if screen == "welcome":
        try:
            welcome.render(
                data=monthly(read_report()),
                on_explore=lambda: _navigate("analysis"),
            )
        except ArtifactError as exc:
            st.error(str(exc))
        return

    _render_platform(screen)
    