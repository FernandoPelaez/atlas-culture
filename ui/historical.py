import streamlit as st

from atlas.artifacts import read_report
from atlas.config import MONTHS
from ui import filters
from ui.charts import number
from ui.resources import monthly

COLUMNS = {
    "estado": "Entidad federativa",
    "recinto": "Museo",
    "anio": "Año",
    "mes": "Mes",
    "nacionales": "Visitantes nacionales",
    "extranjeros": "Visitantes extranjeros",
    "total": "Total de visitantes",
}


def render() -> None:
    data = monthly(read_report())

    with st.container(key="records_page"):
        st.title("Registros históricos")
        st.caption("Consulta los registros mensuales de asistencia a museos.")

        rows = filters.render(data, prefix="records")

        if rows.empty:
            st.info("No existen registros para la selección realizada.")
            return

        months = [None, *sorted(rows["mes"].unique())]
        month_key = "records_month"

        # Restablece el mes cuando cambia la selección de filtros.
        if month_key in st.session_state and st.session_state[month_key] not in months:
            st.session_state[month_key] = None

        month = st.selectbox(
            "Mes",
            months,
            format_func=lambda value: (
                "Todos" if value is None
                else MONTHS[int(value) - 1].capitalize()
            ),
            key=month_key,
        )

        if month is not None:
            rows = rows.loc[rows["mes"].eq(month)]

        # Prepara la presentación sin modificar los datos originales.
        records = rows[list(COLUMNS)].rename(columns=COLUMNS).copy()

        records["Mes"] = records["Mes"].map(
            lambda value: MONTHS[int(value) - 1].capitalize()
        )

        with st.container(
            key="records_actions",
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            wrap=True,
        ):
            st.caption(f"{number(len(records))} registros encontrados")

            st.download_button(
                "Descargar CSV",
                data=records.to_csv(index=False).encode("utf-8-sig"),
                file_name="atlas_culture_registros.csv",
                mime="text/csv",
                key="records_download",
            )

        st.caption(
            "Desplaza la tabla horizontalmente para consultar todas las columnas."
        )

        st.dataframe(
            records,
            width="stretch",
            hide_index=True,
            column_config={
                "Entidad federativa": st.column_config.TextColumn(
                    width="medium",
                ),
                "Museo": st.column_config.TextColumn(
                    width="large",
                ),
                "Año": st.column_config.NumberColumn(
                    format="%d",
                ),
                "Visitantes nacionales": st.column_config.NumberColumn(
                    format="%d",
                ),
                "Visitantes extranjeros": st.column_config.NumberColumn(
                    format="%d",
                ),
                "Total de visitantes": st.column_config.NumberColumn(
                    format="%d",
                ),
            },
        )

        st.caption("Los valores faltantes no representan cero visitantes.")
        st.caption("Fuente: Instituto Nacional de Antropología e Historia (INAH).")
