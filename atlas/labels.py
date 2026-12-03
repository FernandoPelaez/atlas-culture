import numpy as np
import pandas as pd

from atlas.config import LEVELS, MIN_MONTHS

def fit_thresholds(training: pd.DataFrame) -> pd.DataFrame:
    visits = training.dropna(subset=["total"]).groupby("museo_id")["total"]

    # Los terciles establecen los niveles según el historial de cada museo.
    limits = pd.DataFrame({
        "inferior": visits.quantile(1 / 3),
        "superior": visits.quantile(2 / 3),
        "meses": visits.count(),
    })

    eligible = (
        limits["meses"].ge(MIN_MONTHS)
        & limits["inferior"].lt(limits["superior"])
    )

    return limits.loc[eligible]

def label(data: pd.DataFrame, limits: pd.DataFrame) -> pd.Series:
    joined = data.join(limits, on="museo_id")
    required = ["total", "inferior", "superior"]

    if joined[required].isna().any().any():
        raise ValueError("La clasificación requiere observaciones y umbrales válidos.")

    # Los límites inclusivos mantienen una clasificación consistente ante empates.
    conditions = [
        joined["total"].le(joined["inferior"]).to_numpy(dtype=bool),
        joined["total"].le(joined["superior"]).to_numpy(dtype=bool),
    ]

    values = np.select(conditions, LEVELS[:2], default=LEVELS[2])

    return pd.Series(values, index=data.index, name="nivel")