import numpy as np
import pandas as pd

from atlas.config import MIN_MONTHS


def build_features(
    history: pd.DataFrame,
    targets: pd.DataFrame,
) -> pd.DataFrame:
    rows = history.index.get_indexer(targets["periodo"])
    columns = history.columns.get_indexer(targets["estado"])

    if (rows < 0).any() or (columns < 0).any():
        raise ValueError("Existen periodos o entidades desconocidos.")

    def extract(matrix: pd.DataFrame) -> pd.Series:
        return pd.Series(
            matrix.to_numpy()[rows, columns],
            index=targets.index,
        )

    frame = targets[["estado"]].copy()

    frame["anio"] = targets["periodo"].dt.year
    frame["mes"] = targets["periodo"].dt.month

    angle = 2 * np.pi * frame["mes"] / 12

    frame["mes_seno"] = np.sin(angle)
    frame["mes_coseno"] = np.cos(angle)

    # Excluye las observaciones del mes objetivo.
    past = history.shift(1)

    lags = {}

    for offset in (1, 2, 3, 6, 12, 24):
        values = extract(history.shift(offset))
        lags[offset] = values
        frame[f"visitas_lag_{offset}"] = np.log1p(values)

    medians = {}

    for window in (3, 6, 12):
        values = extract(
            past.rolling(window, min_periods=1).median()
        )

        medians[window] = values
        frame[f"mediana_{window}"] = np.log1p(values)

    historical = extract(
        past.expanding(min_periods=1).median()
    )

    frame["mediana_historica"] = np.log1p(historical)

    frame["tendencia_reciente"] = (
        np.log1p(medians[3])
        - np.log1p(medians[12])
    )

    frame["relacion_mensual"] = (
        np.log1p(lags[1])
        - np.log1p(lags[2])
    )

    frame["relacion_estacional"] = (
        np.log1p(lags[12])
        - np.log1p(historical)
    )

    frame["volatilidad_anual"] = extract(
        np.log1p(past)
        .rolling(12, min_periods=2)
        .std()
    )

    lower = extract(
        past.expanding(min_periods=MIN_MONTHS).quantile(1 / 3)
    )

    upper = extract(
        past.expanding(min_periods=MIN_MONTHS).quantile(2 / 3)
    )

    references = (
        ("mensual", lags[1]),
        ("estacional", lags[12]),
        ("trimestral", medians[3]),
    )

    for name, values in references:
        frame[f"distancia_inferior_{name}"] = (
            np.log1p(values) - np.log1p(lower)
        )

        frame[f"distancia_superior_{name}"] = (
            np.log1p(values) - np.log1p(upper)
        )

    available = extract(past.expanding().count())

    return frame.loc[available.ge(MIN_MONTHS)]
