import numpy as np
import pandas as pd

CATEGORIES = ["estado", "museo_id"]

NUMERIC = [
    "anio",
    "mes",
    "horizonte",
    "mes_seno",
    "mes_coseno",
    "meses_recientes",
    "mediana_historica",
    "mediana_anual",
    "mediana_trimestre",
    "mismo_mes_anterior",
    "mediana_estacional",
    "relacion_anual",
    "relacion_trimestre",
    "relacion_estacional",
    "log_mediana_historica",
    "relacion_mes_anterior",
    "relacion_estacional_reciente",
    "tendencia_interanual",
    "tendencia_trimestral_interanual",
    "variacion_estacional",
    "volatilidad_anual",
    "proporcion_ceros_anual",
    "distancia_inferior_estacional",
    "distancia_superior_estacional",
]

FEATURES = [*CATEGORIES, *NUMERIC]


def _calendar_features(
    targets: pd.DataFrame,
    origin: pd.Period,
) -> pd.DataFrame:
    frame = targets[["estado", "museo_id", "periodo"]].copy()

    frame["anio"] = frame["periodo"].dt.year
    frame["mes"] = frame["periodo"].dt.month
    frame["horizonte"] = frame["periodo"].astype("int64") - origin.ordinal

    if not frame["horizonte"].between(1, 12).all():
        raise ValueError("El horizonte debe estar entre uno y doce meses.")

    # Representación cíclica para conservar la continuidad entre meses.
    angle = 2 * np.pi * frame["mes"] / 12

    frame["mes_seno"] = np.sin(angle)
    frame["mes_coseno"] = np.cos(angle)

    return frame


def _historical_features(
    frame: pd.DataFrame,
    history: pd.DataFrame,
    origin: pd.Period,
) -> pd.DataFrame:
    # Excluye observaciones futuras para evitar fugas de información.
    past = history.loc[
        history["periodo"].le(origin)
        & history["total"].notna()
    ]

    year = past.loc[past["periodo"] > origin - 12]
    quarter = year.loc[year["periodo"] > origin - 3]

    previous_year = past.loc[
        past["periodo"].gt(origin - 24)
        & past["periodo"].le(origin - 12)
    ]

    previous_quarter = previous_year.loc[
        previous_year["periodo"] > origin - 15
    ]

    seasonal = past.loc[past["periodo"] > origin - 60]
    recent_seasonal = past.loc[past["periodo"] > origin - 36]

    recent_counts = year.groupby("museo_id").size()
    frame["meses_recientes"] = frame["museo_id"].map(recent_counts).fillna(0)

    historical_windows = {
        "mediana_historica": past,
        "mediana_anual": year,
        "mediana_trimestre": quarter,
        "mediana_anual_anterior": previous_year,
        "mediana_trimestre_anterior": previous_quarter,
    }

    for column, observations in historical_windows.items():
        medians = observations.groupby("museo_id")["total"].median()
        frame[column] = frame["museo_id"].map(medians)

    seasonal_windows = {
        "mismo_mes_anterior": year,
        "mismo_mes_dos_anios": previous_year,
        "mediana_estacional": seasonal,
        "mediana_estacional_reciente": recent_seasonal,
    }

    for column, observations in seasonal_windows.items():
        medians = observations.groupby(["museo_id", "mes"])["total"].median()
        frame = frame.join(medians.rename(column), on=["museo_id", "mes"])

    return frame


def _distribution_features(
    frame: pd.DataFrame,
    history: pd.DataFrame,
    origin: pd.Period,
) -> pd.DataFrame:
    past = history.loc[
        history["periodo"].le(origin)
        & history["total"].notna()
    ]

    year = past.loc[past["periodo"] > origin - 12]
    historical = past.groupby("museo_id")["total"]

    # Calcula los terciles únicamente con información disponible al corte.
    lower = historical.quantile(1 / 3)
    upper = historical.quantile(2 / 3)

    frame["tercil_inferior"] = frame["museo_id"].map(lower)
    frame["tercil_superior"] = frame["museo_id"].map(upper)

    logarithmic = np.log1p(year["total"].astype(float))
    volatility = logarithmic.groupby(year["museo_id"]).std(ddof=0)

    zero_rate = year["total"].eq(0).groupby(year["museo_id"]).mean()

    frame["volatilidad_anual"] = frame["museo_id"].map(volatility)
    frame["proporcion_ceros_anual"] = frame["museo_id"].map(zero_rate)

    return frame


def _relative_features(frame: pd.DataFrame) -> pd.DataFrame:
    seasonal_reference = frame["mismo_mes_anterior"]
    seasonal_reference = seasonal_reference.fillna(frame["mediana_estacional"])
    seasonal_reference = seasonal_reference.fillna(frame["mediana_historica"])

    frame["referencia_estacional"] = seasonal_reference

    frame["log_mediana_historica"] = np.log1p(
        frame["mediana_historica"].astype(float)
    )

    comparisons = {
        "relacion_anual": (
            "mediana_anual", "mediana_historica"
        ),
        "relacion_trimestre": (
            "mediana_trimestre", "mediana_historica"
        ),
        "relacion_estacional": (
            "mediana_estacional", "mediana_historica"
        ),
        "relacion_mes_anterior": (
            "mismo_mes_anterior", "mediana_historica"
        ),
        "relacion_estacional_reciente": (
            "mediana_estacional_reciente", "mediana_historica"
        ),
        "tendencia_interanual": (
            "mediana_anual", "mediana_anual_anterior"
        ),
        "tendencia_trimestral_interanual": (
            "mediana_trimestre", "mediana_trimestre_anterior"
        ),
        "variacion_estacional": (
            "mismo_mes_anterior", "mismo_mes_dos_anios"
        ),
        "distancia_inferior_estacional": (
            "referencia_estacional", "tercil_inferior"
        ),
        "distancia_superior_estacional": (
            "referencia_estacional", "tercil_superior"
        ),
    }

    # Las diferencias logarítmicas permiten comparar recintos de distinta afluencia.
    for column, (current, reference) in comparisons.items():
        current_log = np.log1p(frame[current].astype(float))
        reference_log = np.log1p(frame[reference].astype(float))

        frame[column] = current_log - reference_log

    return frame


def as_of_features(
    history: pd.DataFrame,
    origin: pd.Period,
    targets: pd.DataFrame,
) -> pd.DataFrame:
    """Construye las variables disponibles al momento del pronóstico."""
    frame = _calendar_features(targets, origin)
    frame = _historical_features(frame, history, origin)
    frame = _distribution_features(frame, history, origin)
    frame = _relative_features(frame)

    frame[NUMERIC] = frame[NUMERIC].astype(float)

    return frame[FEATURES]