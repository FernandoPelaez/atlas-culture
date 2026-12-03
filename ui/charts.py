import json
import unicodedata
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from atlas.statistics import trend

MAP_PATH = Path(__file__).resolve().parents[1] / "assets" / "images" / "mexico.geojson"

STATE_ALIASES = {
    "estado de mexico": "mexico",
    "distrito federal": "ciudad de mexico",
    "cdmx": "ciudad de mexico",
    "coahuila de zaragoza": "coahuila",
    "michoacan de ocampo": "michoacan",
    "veracruz de ignacio de la llave": "veracruz",
    "queretaro de arteaga": "queretaro",
}


def visit_chart(rows: pd.DataFrame) -> None:
    series = trend(rows)

    # Conserva los periodos faltantes sin interpolar sus valores.
    figure = go.Figure(
        go.Scatter(
            x=series["periodo"],
            y=series["visitantes"].astype(float),
            mode="lines+markers",
            connectgaps=False,
            line=dict(color="#801C30", width=2.5),
            marker=dict(color="#801C30", size=6),
            hovertemplate=(
                "%{x|%m/%Y}<br>"
                "%{y:,.0f} visitantes<extra></extra>"
            ),
        )
    )

    figure.update_layout(
        height=320,
        autosize=True,
        margin=dict(l=8, r=12, t=12, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        dragmode=False,
        hovermode="closest",
        hoverlabel=dict(
            bgcolor="#500F20",
            font_color="#FFFFFF",
        ),
        xaxis=dict(
            nticks=5,
            tickformat="%m/%Y",
            fixedrange=True,
            showgrid=False,
            automargin=True,
        ),
        yaxis=dict(
            rangemode="tozero",
            nticks=5,
            fixedrange=True,
            showgrid=True,
            gridcolor="rgba(80,15,32,0.10)",
            zeroline=False,
            automargin=True,
        ),
    )

    st.plotly_chart(
        figure,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
        alt=(
            "Visitantes por mes en los registros completos de la selección. "
            "Los huecos indican falta de datos."
        ),
    )


def number(value: int | float | None) -> str:
    if pd.isna(value):
        return "Sin dato"

    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"


def _normalize_state(name: str) -> str:
    # Unifica los nombres de las entidades entre ambas fuentes.
    normalized = unicodedata.normalize("NFKD", str(name))
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    normalized = " ".join(normalized.casefold().split())

    return STATE_ALIASES.get(normalized, normalized)


def museum_coverage(data: pd.DataFrame) -> pd.Series:
    return data.groupby(
        data["estado"].map(_normalize_state)
    )["museo_id"].nunique()


@st.cache_data(max_entries=1, show_spinner=False)
def _load_geography() -> dict:
    geography = json.loads(MAP_PATH.read_text(encoding="utf-8"))

    # Ajusta la orientación de los anillos a la convención de D3.
    for feature in geography["features"]:
        geometry = feature["geometry"]
        coordinates = geometry["coordinates"]

        if geometry["type"] == "Polygon":
            polygons = [coordinates]
        elif geometry["type"] == "MultiPolygon":
            polygons = coordinates
        else:
            raise ValueError("Geometría geográfica no compatible.")

        for polygon in polygons:
            for index, ring in enumerate(polygon):
                area = sum(
                    a[0] * b[1] - b[0] * a[1]
                    for a, b in zip(ring, ring[1:])
                )

                if (index == 0 and area > 0) or (index > 0 and area < 0):
                    ring.reverse()

    return geography


def museum_map(coverage: pd.Series) -> go.Figure:
    geography = _load_geography()

    properties = [
        feature["properties"]
        for feature in geography["features"]
    ]

    names = [item["nomgeo"] for item in properties]
    states = [_normalize_state(name) for name in names]
    unmatched = set(coverage.index) - set(states)

    if unmatched:
        raise ValueError(
            "Entidades sin correspondencia geográfica: "
            + ", ".join(sorted(unmatched))
        )

    counts = [int(coverage.get(state, 0)) for state in states]

    figure = go.Figure(
        go.Choropleth(
            geojson=geography,
            featureidkey="properties.cvegeo",
            locationmode="geojson-id",
            locations=[item["cvegeo"] for item in properties],
            z=counts,
            text=names,
            colorscale=[
                [0, "#F1DEC5"],
                [0.5, "#D8A397"],
                [1, "#801C30"],
            ],
            zmin=0,
            zmax=max(max(counts), 1),
            showscale=False,
            marker_line_color="#FBF5EC",
            marker_line_width=0.8,
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Museos: %{z}<extra></extra>"
            ),
        )
    )

    figure.update_geos(
        fitbounds="geojson",
        visible=False,
        projection_type="mercator",
        bgcolor="rgba(0,0,0,0)",
    )

    figure.update_layout(
        height=300,
        autosize=True,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(
            bgcolor="#500F20",
            font_color="#FFFFFF",
        ),
    )

    return figure