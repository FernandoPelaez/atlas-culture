from math import floor

import streamlit as st

from atlas.artifacts import (
    ArtifactError,
    read_report,
    read_state_report,
)
from atlas.config import MONTHLY, STATE_MODEL
from atlas.groq import RecommendationError, recommend_state
from atlas.state_prediction import predict_state
from ui.charts import number
from ui.resources import groq_key, monthly, state_model


@st.dialog(
    "Recomendaciones estratégicas",
    width="medium",
    on_dismiss="rerun",
)
def _advice_dialog(result: dict, key: str) -> None:
    st.caption(
        f"{result['estado']} · {result['periodo']}"
    )

    advice = st.session_state.get("consejos_estatales")

    if advice is None:
        try:
            with st.spinner("Generando recomendaciones…"):
                advice = recommend_state(result, key)
                st.session_state["consejos_estatales"] = advice

        except RecommendationError as exc:
            st.warning(str(exc))

    if advice is not None:
        for field, message in advice.actions.items():
            st.markdown(f"**{field.capitalize()}**")
            st.markdown(message)

        st.caption(
            f"Propuestas generadas mediante {advice.model}, "
            "sujetas a revisión por los responsables "
            "de los museos incluidos."
        )

    if st.button(
        "Cerrar",
        key="close_advice_estatal",
        width="stretch",
    ):
        st.rerun()


def _show_advice(result: dict) -> None:
    with st.container(key="prediction_advice"):
        st.subheader("Recomendaciones estratégicas")

        key = groq_key()

        if not key:
            st.info(
                "El servicio de recomendaciones no está configurado."
            )
            return

        label = (
            "Ver recomendaciones"
            if st.session_state.get("consejos_estatales")
            else "Generar recomendaciones"
        )

        if st.button(
            label,
            key="solicitar_consejos_estatal",
            width="stretch",
        ):
            _advice_dialog(result, key)


def _show_metrics(report: dict) -> None:
    metrics = report["prueba"]

    with st.container(key="prediction_metrics"):
        st.subheader("Rendimiento del modelo")
        st.caption("Gradient Boosting · Clasificación estatal")

        accuracy, f1 = st.columns(2, wrap=True)

        accuracy.metric(
            "Exactitud",
            f"{metrics['accuracy']:.2%}",
        )

        f1.metric(
            "F1 macro",
            f"{metrics['f1_macro']:.2%}",
        )

        period = report["periodos"]["prueba"]

        st.caption(
            f"Periodo de evaluación: {period['inicio']} a "
            f"{period['fin']}. "
            f"{report['entidades']} entidades federativas evaluadas."
        )


def _show_result(result: dict, report: dict) -> None:
    with st.container(key="prediction_result"):
        st.subheader("Resultado de la predicción")

        st.caption(
            f"{result['estado']} · {result['periodo']}"
        )

        estimated, probabilities = st.columns(2, wrap=True)

        with estimated:
            st.metric(
                "Afluencia estimada",
                result["nivel"],
            )

        with probabilities:
            st.markdown("**Probabilidades del modelo**")

            for level, probability in result["probabilidades"].items():
                st.progress(
                    probability,
                    text=f"{level} · {probability:.1%}",
                )

        st.subheader("Contexto histórico")

        visits, museums = st.columns(2, wrap=True)

        visits.metric(
            "Visitantes del último mes",
            number(result["visitas_ultimo_mes"]),
        )

        museums.metric(
            "Museos incluidos",
            number(result["museos"]),
        )

        threshold = floor(result["umbral_baja"])

        st.caption(
            f"Afluencia baja: hasta {number(threshold)} "
            "visitantes en conjunto. "
            "Por encima de este umbral, la afluencia "
            "se clasifica como media o alta."
        )

    _show_advice(result)
    _show_metrics(report)


def _clear_result() -> None:
    st.session_state.pop("resultado_estatal", None)
    st.session_state.pop("consejos_estatales", None)


def render() -> None:
    original = read_report()
    report = read_state_report()

    # Evita combinar el modelo con datos mensuales incompatibles.
    if (
        original["sha256"][MONTHLY.name]
        != report["sha256"][MONTHLY.name]
    ):
        raise ArtifactError(
            "El modelo estatal requiere regeneración. "
            "Ejecuta python -m atlas.state_build."
        )

    data = monthly(original)
    bundle = state_model(report)

    states = sorted(bundle["umbrales"].index)
    observed = data.loc[data["total"].notna(), "periodo"]

    if not states or observed.empty:
        st.info(
            "No existen datos disponibles para realizar predicciones."
        )
        return

    cutoff = observed.max()

    st.caption(
        "Anticipa los periodos de baja afluencia "
        "en los museos incluidos de cada entidad federativa."
    )

    st.caption(
        f"Corte de datos: {cutoff}. "
        "Horizonte de predicción: 1 mes."
    )

    with st.container(key="prediction_filters"):
        state = st.selectbox(
            "Entidad federativa",
            states,
            key="estado_pred_estatal",
        )

        st.caption(f"Periodo pronosticado: {cutoff + 1}.")

    request = (
        state,
        str(cutoff),
        report["sha256"][STATE_MODEL.name],
        report["sha256"][MONTHLY.name],
    )

    saved = st.session_state.get("resultado_estatal")

    # Invalida la predicción y sus recomendaciones al cambiar la selección.
    if saved and saved[0] != request:
        _clear_result()

    if st.button(
        "Generar predicción",
        type="primary",
        width="stretch",
        key="predecir_estatal",
    ):
        _clear_result()

        try:
            result = predict_state(data, bundle, state)

            st.session_state["resultado_estatal"] = (
                request,
                result,
            )

        except ValueError as exc:
            st.warning(str(exc))

    saved = st.session_state.get("resultado_estatal")

    if saved and saved[0] == request:
        _show_result(saved[1], report)
