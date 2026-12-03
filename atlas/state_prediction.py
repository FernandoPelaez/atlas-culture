import numpy as np
import pandas as pd

from threadpoolctl import threadpool_limits

from atlas.state_data import monthly_history
from atlas.state_features import build_features


def predict_state(
    data: pd.DataFrame,
    bundle: dict,
    state: str,
) -> dict:
    model = bundle["modelo"]
    limits = bundle["umbrales"]
    roster = bundle["museos"]

    if state not in limits.index:
        raise ValueError("La entidad seleccionada no está disponible.")

    observed = data.loc[data["total"].notna(), "periodo"]

    if observed.empty:
        raise ValueError("No existen observaciones históricas.")

    cutoff = observed.max()
    period = cutoff + 1

    museums = roster.loc[roster["estado"].eq(state)]

    history = monthly_history(data, museums, period)

    # El pronóstico requiere información completa del último mes.
    last_visits = history.loc[cutoff, state]

    if pd.isna(last_visits):
        raise ValueError(
            "La entidad no cuenta con datos completos del último mes."
        )

    targets = pd.DataFrame({
        "estado": [state],
        "periodo": pd.PeriodIndex([period], freq="M"),
    })

    features = build_features(history, targets)

    if features.empty:
        raise ValueError("El historial disponible es insuficiente.")

    if features.columns.tolist() != bundle["variables"]:
        raise ValueError(
            "Las variables no coinciden con el modelo entrenado."
        )

    with threadpool_limits(limits=1):
        prediction = model.predict(features)[0]
        probabilities = model.predict_proba(features)[0]

    if (
        not np.isfinite(probabilities).all()
        or not np.allclose(probabilities.sum(), 1.0)
        or (probabilities < 0).any()
        or (probabilities > 1).any()
    ):
        raise ValueError("El modelo generó probabilidades inválidas.")

    return {
        "estado": state,
        "periodo": str(period),
        "corte_datos": str(cutoff),
        "horizonte_meses": 1,
        "nivel": str(prediction),
        "museos": len(museums),
        "visitas_ultimo_mes": int(last_visits),
        "umbral_baja": float(limits.loc[state, "inferior"]),
        "probabilidades": {
            str(level): float(probability)
            for level, probability in zip(
                model.classes_,
                probabilities,
                strict=True,
            )
        },
    }
