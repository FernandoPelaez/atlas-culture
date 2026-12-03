import base64
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import streamlit as st

from ui.charts import museum_coverage, museum_map, number
from ui.theme import apply_theme

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
ICONS_DIR = ASSETS_DIR / "icons"

FEATURES = (
    (
        "analysis",
        "Analiza",
        "Explora las estadísticas de asistencia por museo, año y mes.",
    ),
    (
        "calendar",
        "Consulta",
        "Accede a los registros de cada recinto.",
    ),
    (
        "prediction",
        "Predice",
        "Estima la demanda futura y obtén recomendaciones para la planificación.",
    ),
)


def _icon(name: str, color: str = "#801C30") -> str:
    # Codifica los SVG locales para garantizar su renderizado en Streamlit.
    svg = (ICONS_DIR / f"{name}.svg").read_text(encoding="utf-8")
    svg = svg.replace("currentColor", color)
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")

    return f'<img src="data:image/svg+xml;base64,{encoded}" alt="">'


@st.cache_data(show_spinner=False)
def _museum_image() -> str:
    image = (IMAGES_DIR / "museum.webp").read_bytes()
    encoded = base64.b64encode(image).decode("ascii")

    return f"data:image/webp;base64,{encoded}"


def _render_header(on_explore: Callable[[], None]) -> None:
    with st.container(
        key="welcome_header",
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        wrap=True,
    ):
        st.html(
            f"""
            <div class="welcome-brand">
                {_icon("museum", "#F1DEC5")}
                <span>Atlas Culture</span>
            </div>
            """,
            width="content",
        )

        with st.container(
            horizontal=True,
            width="content",
            vertical_alignment="center",
            wrap=True,
        ):
            with st.container(
                key="welcome_explore",
                width="content",
            ):
                st.button(
                    "Explorar plataforma",
                    key="welcome_explore_button",
                    on_click=on_explore,
                )


def _render_hero() -> None:
    st.html(
        f"""
        <section class="welcome-hero"
                 style="--museum-image: url('{_museum_image()}')">
            <div class="welcome-hero-content">
                <h1>Bienvenido</h1>
                <p>
                    Conoce el comportamiento histórico de los
                    recintos culturales y anticipa la asistencia
                    de visitantes mediante el análisis de datos
                    y el aprendizaje automático.
                </p>
            </div>
        </section>
        """
    )


def _render_features() -> None:
    items = "".join(
        f"""
        <article class="welcome-feature">
            <div class="welcome-icon">
                {_icon(icon)}
            </div>
            <div>
                <h3>{title}</h3>
                <p>{description}</p>
            </div>
        </article>
        """
        for icon, title, description in FEATURES
    )

    st.html(f'<section class="welcome-features">{items}</section>')


def _render_statistics(
    data: pd.DataFrame,
    coverage: pd.Series,
) -> None:
    statistics = (
        ("museum", data["museo_id"].nunique(), "Museos"),
        ("location", len(coverage), "Entidades federativas"),
        ("database", len(data), "Registros mensuales"),
    )

    items = "".join(
        f"""
        <div class="welcome-stat">
            <div class="welcome-icon">
                {_icon(icon)}
            </div>
            <div>
                <span class="welcome-stat-value">{number(value)}</span>
                <span class="welcome-stat-label">{label}</span>
            </div>
        </div>
        """
        for icon, value, label in statistics
    )

    st.html(f'<div class="welcome-stats">{items}</div>')


def _render_coverage(data: pd.DataFrame) -> None:
    # Reutiliza la distribución geográfica definida en charts.py.
    coverage = museum_coverage(data)

    with st.container(key="welcome_coverage"):
        description, map_column, statistics = st.columns(
            (1.1, 1.6, 1.1),
            vertical_alignment="center",
            wrap=True,
        )

        with description:
            st.html(
                """
                <div class="welcome-coverage-description">
                    <h2>Museos del INAH en México</h2>
                    <p>
                        Descubre la distribución geográfica
                        de los recintos incluidos en el estudio.
                    </p>
                </div>
                """
            )

        with map_column:
            try:
                st.plotly_chart(
                    museum_map(coverage),
                    width="stretch",
                    theme=None,
                    config={
                        "displayModeBar": False,
                        "scrollZoom": False,
                        "responsive": True,
                    },
                )
            except ValueError as exc:
                st.error(str(exc))

        with statistics:
            _render_statistics(data, coverage)


def render(
    data: pd.DataFrame,
    on_explore: Callable[[], None],
) -> None:
    apply_theme("welcome")

    with st.container(key="welcome_page", gap=None):
        _render_header(on_explore)
        _render_hero()
        _render_features()
        _render_coverage(data)
