import streamlit as st

from atlas.artifacts import read_report
from atlas.config import MONTHS
from atlas.groq import RecommendationError, recommend
from atlas.prediction import Forecaster, Prediction
from ui import state_predictions
from ui.charts import number
from ui.resources import forecaster, groq_key


@st.dialog(
    "Recomendaciones estratégicas",
    width="medium",
    on_dismiss="rerun",
)
def _advice_dialog(result: Prediction, key: str) -> None:
    st.caption(f"{result.museum} · {result.period}")

    # Reutiliza las recomendaciones de la predicción vigente.
    advice = st.session_state.get("consejos")

    if advice is None:
        try:
            with st.spinner("Generando recomendaciones…"):
                advice = recommend(result, key)
                st.session_state["consejos"] = advice

        except RecommendationError as exc:
            st.warning(str(exc))
            return

    for field, message in advice.actions.items():
        st.markdown(f"**{field.capitalize()}**")
        st.markdown(message)

    st.caption(
        f"Propuestas generadas mediante {advice.model}, "
        "sujetas a revisión por el equipo del museo."
    )

    if st.button("Cerrar", key="close_advice", width="stretch"):
        st.rerun()


def show_advice(result: Prediction) -> None:
    with st.container(key="prediction_advice"):
        st.subheader("Recomendaciones estratégicas")

        key = groq_key()

        if not key:
            st.info("El servicio de recomendaciones no está configurado.")
            return

        label = (
            "Ver recomendaciones"
            if st.session_state.get("consejos")
            else "Generar recomendaciones"
        )

        if st.button(
            label,
            key="solicitar_consejos",
            width="stretch",
        ):
            _advice_dialog(result, key)


def _show_model_metrics(report: dict) -> None:
    metrics = report["prueba"]

    with st.container(key="prediction_metrics"):
        st.subheader("Rendimiento del modelo")
        st.caption(report["algoritmo"])

        accuracy, f1 = st.columns(2, wrap=True)

        accuracy.metric(
            "Exactitud",
            f"{metrics['accuracy']:.2%}",
        )

        f1.metric(
            "F1 macro",
            f"{metrics['f1_macro']:.2%}",
        )


def show_prediction(result: Prediction, report: dict) -> None:
    with st.container(key="prediction_result"):
        st.subheader("Resultado de la predicción")
        st.caption(f"{result.museum} · {result.period}")

        estimated, probabilities = st.columns(2, wrap=True)

        with estimated:
            st.metric("Afluencia estimada", result.level)

        with probabilities:
            st.markdown("**Probabilidades del modelo**")

            for level, probability in result.probabilities.items():
                st.progress(
                    probability,
                    text=f"{level} · {probability:.1%}",
                )

        st.subheader("Contexto histórico")

        st.metric(
            "Mediana histórica del mismo mes",
            number(result.seasonal_median),
        )

        st.caption(
            f"Basada en {result.seasonal_months} "
            f"registros completos hasta {result.cutoff}."
        )

        st.caption(
            f"Umbrales de afluencia del museo: "
            f"baja hasta {number(result.lower)}, "
            f"media hasta {number(result.upper)} "
            "y alta por encima de este valor."
        )

    show_advice(result)
    _show_model_metrics(report)


def _selection(
    service: Forecaster,
) -> tuple[str, str, int, int]:
    directory = service.available

    with st.container(key="prediction_filters"):
        state_column, museum_column = st.columns(2, wrap=True)

        with state_column:
            state = st.selectbox(
                "Entidad federativa",
                sorted(directory["estado"].unique()),
                key="estado_pred",
            )

        museums = directory.loc[
            directory["estado"].eq(state),
            "recinto",
        ]

        museum_options = museums.index.tolist()

        # Restablece el museo cuando cambia la entidad.
        if st.session_state.get("museo_pred") not in museum_options:
            st.session_state.pop("museo_pred", None)

        with museum_column:
            museum = st.selectbox(
                "Museo",
                museum_options,
                format_func=museums.get,
                key="museo_pred",
            )

        year_column, month_column = st.columns(2, wrap=True)

        with year_column:
            year = st.selectbox(
                "Año",
                service.periods.year.unique().tolist(),
                key="anio_pred",
            )

        months = service.periods[
            service.periods.year == year
        ].month.tolist()

        if st.session_state.get("mes_pred") not in months:
            st.session_state.pop("mes_pred", None)

        with month_column:
            month = st.selectbox(
                "Mes",
                months,
                format_func=lambda value: MONTHS[value - 1].capitalize(),
                key="mes_pred",
            )

    return state, museum, month, year


def _render_museum() -> None:
    report = read_report()
    service = forecaster(report)

    st.caption(
        "Anticipa el nivel de asistencia y planifica "
        "los recursos del recinto cultural."
    )

    st.caption(
        f"Corte de datos: {service.cutoff}. "
        "Horizonte de predicción: 12 meses."
    )

    if service.available.empty or len(service.periods) == 0:
        st.info(
            "No existen recintos o periodos disponibles "
            "para realizar predicciones."
        )
        return

    state, museum, month, year = _selection(service)

    # Vincula el resultado con la selección y los artefactos vigentes.
    request = (
        state,
        museum,
        month,
        year,
        report["sha256"]["modelo.pkl"],
        report["sha256"]["mensual.csv"],
    )

    saved = st.session_state.get("resultado")

    if saved and saved[0] != request:
        st.session_state.pop("resultado", None)
        st.session_state.pop("consejos", None)

    if st.button(
        "Generar predicción",
        type="primary",
        width="stretch",
        key="predecir",
    ):
        st.session_state.pop("resultado", None)
        st.session_state.pop("consejos", None)

        try:
            result = service.predict(state, museum, month, year)
            st.session_state["resultado"] = (request, result)

        except ValueError as exc:
            st.warning(str(exc))

    saved = st.session_state.get("resultado")

    if saved and saved[0] == request:
        show_prediction(saved[1], report)


def render() -> None:
    with st.container(key="prediction_page"):
        st.title("Predicción de afluencia")

        mode = st.selectbox(
            "Modalidad de predicción",
            ("Por museo", "Por entidad federativa"),
            key="prediction_mode",
        )

        if mode == "Por entidad federativa":
            state_predictions.render()
        else:
            _render_museum()
