import pandas as pd
import streamlit as st

from atlas.artifacts import read_report
from atlas.config import MONTHS
from atlas.statistics import summarize, trend
from ui import filters
from ui.charts import number, visit_chart
from ui.resources import monthly


def _peak_month(rows: pd.DataFrame) -> str:
    # Excluye los periodos sin información.
    series = trend(rows).dropna(subset=["visitantes"])

    if series.empty:
        return "Sin dato"

    period = series.loc[series["visitantes"].idxmax(), "periodo"]
    return f"{MONTHS[period.month - 1].capitalize()} {period.year}"


def render() -> None:
    data = monthly(read_report())

    with st.container(key="analysis_page"):
        st.title("Análisis de asistencia")
        st.caption("Consulta el comportamiento histórico de los visitantes.")

        rows = filters.render(data, prefix="analysis")

        if rows.empty:
            st.info("No existen registros para la selección realizada.")
            return

        stats = summarize(rows)

        with st.container(key="analysis_metrics"):
            total, median, peak = st.columns(3, wrap=True)

            total.metric("Visitas registradas", number(stats.visitors))
            median.metric("Mediana mensual por museo", number(stats.median))
            peak.metric("Mes con más visitas", _peak_month(rows))

        # Los registros sin total no se contabilizan como cero.
        st.caption(
            f"{number(stats.complete)} de {number(len(rows))} registros "
            "contienen un total de visitantes."
        )

        st.subheader("Evolución de la asistencia")

        if stats.complete:
            visit_chart(rows)
        else:
            st.info("No hay datos suficientes para mostrar la evolución.")
            