import pandas as pd
import streamlit as st

from atlas.statistics import catalog, history


def render(data: pd.DataFrame, *, prefix: str) -> pd.DataFrame:
    directory = catalog(data)
    states = sorted(directory["estado"].unique())

    with st.container(key=f"{prefix}_filters"):
        state_column, museum_column, year_column = st.columns(3, wrap=True)

        with state_column:
            state = st.selectbox(
                "Entidad federativa",
                [None, *states],
                format_func=lambda value: "Todas" if value is None else value,
                key=f"{prefix}_state",
            )

        # Limita los museos a la entidad seleccionada.
        museums = directory if state is None else directory.loc[directory["estado"].eq(state)]
        museum_options = [None, *museums.index.tolist()]
        museum_key = f"{prefix}_museum"

        if museum_key in st.session_state and st.session_state[museum_key] not in museum_options:
            st.session_state[museum_key] = None

        with museum_column:
            museum = st.selectbox(
                "Museo",
                museum_options,
                format_func=lambda value: "Todos" if value is None else f"{museums.at[value, 'recinto']} ({museums.at[value, 'estado']})",
                key=museum_key,
            )

        series = history(data, state=state, museum=museum)
        years = sorted(series["anio"].unique(), reverse=True)
        year_options = [*years, None]
        year_key = f"{prefix}_year"

        # Restablece el año si no está disponible en la nueva selección.
        if year_key in st.session_state and st.session_state[year_key] not in year_options:
            st.session_state[year_key] = year_options[0]

        with year_column:
            year = st.selectbox(
                "Año",
                year_options,
                format_func=lambda value: "Todos" if value is None else str(value),
                key=year_key,
            )

    return history(series, year=year)