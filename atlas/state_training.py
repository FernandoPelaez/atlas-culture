import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    f1_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

from atlas.config import LEVELS, SEED, TRAIN_END, VALID_END
from atlas.labels import fit_thresholds, label
from atlas.state_data import (
    monthly_history,
    select_roster,
    state_records,
)
from atlas.state_features import build_features

STATE_LEVELS = ("Baja", "Media o alta")
STATE_TEST_END = "2026-09"


def _create_model(features: pd.DataFrame):
    numeric = [
        column for column in features.columns
        if column != "estado"
    ]

    preprocessor = ColumnTransformer([
        (
            "estado",
            OrdinalEncoder(
                handle_unknown="use_encoded_value",
                unknown_value=-1,
            ),
            ["estado"],
        ),
        ("historia", "passthrough", numeric),
    ])

    return make_pipeline(
        preprocessor,
        HistGradientBoostingClassifier(
            categorical_features=[0],
            max_iter=200,
            max_leaf_nodes=7,
            l2_regularization=2,
            learning_rate=0.08,
            early_stopping=False,
            random_state=SEED,
        ),
    )


def _evaluate(model, features: pd.DataFrame, actual: pd.Series) -> dict:
    predictions = model.predict(features)
    probabilities = model.predict_proba(features)

    if (
        not np.isfinite(probabilities).all()
        or not np.allclose(probabilities.sum(axis=1), 1.0)
    ):
        raise ValueError("El modelo generó probabilidades inválidas.")

    return {
        "accuracy": float(accuracy_score(actual, predictions)),
        "balanced_accuracy": float(
            balanced_accuracy_score(actual, predictions)
        ),
        "f1_macro": float(
            f1_score(
                actual,
                predictions,
                labels=list(STATE_LEVELS),
                average="macro",
                zero_division=0,
            )
        ),
        "aciertos": int(
            np.count_nonzero(actual.to_numpy() == predictions)
        ),
        "observaciones": len(actual),
        "clasificacion": classification_report(
            actual,
            predictions,
            labels=list(STATE_LEVELS),
            output_dict=True,
            zero_division=0,
        ),
    }


def train_state(data: pd.DataFrame) -> tuple[dict, dict]:
    train_end = pd.Period(TRAIN_END, freq="M")
    valid_end = pd.Period(VALID_END, freq="M")
    test_end = pd.Period(STATE_TEST_END, freq="M")

    if data["periodo"].max() < test_end:
        raise ValueError("El dataset no alcanza el periodo de prueba.")

    roster = select_roster(data, train_end)
    history = monthly_history(data, roster, test_end)
    records = state_records(history)

    reference = records.assign(museo_id=records["estado"])

    # Los umbrales se ajustan exclusivamente con el entrenamiento.
    limits = fit_thresholds(
        reference.loc[reference["periodo"].le(train_end)]
    )

    targets = reference.loc[
        reference["total"].notna()
        & reference["estado"].isin(limits.index)
    ]

    x = build_features(history, targets)

    original = label(targets.loc[x.index], limits)

    y = original.where(
        original.eq(LEVELS[0]),
        STATE_LEVELS[1],
    )

    dates = targets.loc[x.index, "periodo"]

    fit = dates.index[dates.le(train_end)]

    valid = dates.index[
        dates.gt(train_end) & dates.le(valid_end)
    ]

    test = dates.index[
        dates.gt(valid_end) & dates.le(test_end)
    ]

    for indices in (fit, valid, test):
        if indices.empty or set(y.loc[indices]) != set(STATE_LEVELS):
            raise ValueError(
                "Los periodos requieren observaciones de ambas clases."
            )

    model = _create_model(x)

    # Conserva la configuración del experimento aprobado.
    with threadpool_limits(limits=1):
        model.fit(x.loc[fit], y.loc[fit])

        validation = _evaluate(
            model,
            x.loc[valid],
            y.loc[valid],
        )

        testing = _evaluate(
            model,
            x.loc[test],
            y.loc[test],
        )

    states = roster["estado"].nunique()

    expected_valid = states * (
        valid_end.ordinal - train_end.ordinal
    )

    expected_test = states * (
        test_end.ordinal - valid_end.ordinal
    )

    bundle = {
        "modelo": model,
        "umbrales": limits,
        "museos": roster,
        "variables": x.columns.tolist(),
        "niveles": STATE_LEVELS,
        "horizonte_meses": 1,
    }

    report = {
        "algoritmo": "HistGradientBoostingClassifier",
        "granularidad": "entidad_federativa",
        "horizonte_meses": 1,
        "semilla": SEED,
        "niveles": list(STATE_LEVELS),
        "variables_predictivas": x.shape[1],
        "museos": len(roster),
        "entidades": len(limits),
        "periodos": {
            "entrenamiento": {
                "inicio": str(dates.loc[fit].min()),
                "fin": str(train_end),
                "observaciones": len(fit),
            },
            "validacion": {
                "inicio": str(train_end + 1),
                "fin": str(valid_end),
                "observaciones": len(valid),
                "cobertura": len(valid) / expected_valid,
            },
            "prueba": {
                "inicio": str(valid_end + 1),
                "fin": str(test_end),
                "observaciones": len(test),
                "cobertura": len(test) / expected_test,
            },
        },
        "validacion": validation,
        "prueba": testing,
    }

    return bundle, report
