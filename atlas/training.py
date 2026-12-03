import pandas as pd

from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from atlas.config import LEVELS, SEED, TRAIN_END, VALID_END
from atlas.evaluation import scores
from atlas.features import CATEGORIES, NUMERIC, as_of_features
from atlas.labels import fit_thresholds, label

TEMPORAL_HALF_LIFE_MONTHS: int | None = None


def candidates() -> dict[str, Pipeline]:
    linear_inputs = ColumnTransformer([
        ("recintos", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
        ("historia", make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
        ), NUMERIC),
    ])

    tree_inputs = ColumnTransformer([
        ("recintos", OrdinalEncoder(
            handle_unknown="use_encoded_value",
            unknown_value=-1,
        ), CATEGORIES),
        ("historia", "passthrough", NUMERIC),
    ])

    forest_inputs = ColumnTransformer([
        ("recintos", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
        ("historia", SimpleImputer(strategy="median"), NUMERIC),
    ])

    return {
        "Regresión logística": make_pipeline(
            linear_inputs,
            LogisticRegression(
                C=10.0,
                class_weight="balanced",
                max_iter=600,
                random_state=SEED,
            ),
        ),
        "Gradient boosting por histogramas": make_pipeline(
            tree_inputs,
            HistGradientBoostingClassifier(
                categorical_features=[0, 1],
                max_iter=200,
                max_leaf_nodes=7,
                l2_regularization=2,
                learning_rate=0.08,
                early_stopping=False,
                random_state=SEED,
            ),
        ),
        "Random Forest": make_pipeline(
            clone(forest_inputs),
            RandomForestClassifier(
                n_estimators=150,
                min_samples_leaf=4,
                random_state=SEED,
                n_jobs=2,
            ),
        ),
        "Extra Trees": make_pipeline(
            clone(forest_inputs),
            ExtraTreesClassifier(
                n_estimators=150,
                min_samples_leaf=4,
                random_state=SEED,
                n_jobs=2,
            ),
        ),
    }


def forecast_examples(data: pd.DataFrame) -> pd.DataFrame:
    observed = data.dropna(subset=["total"])
    periods = observed["periodo"]

    # Cada ciclo utiliza los datos disponibles al cierre de septiembre.
    cycle = periods.dt.year - periods.dt.month.le(9).astype(int)
    blocks = []

    for year, targets in observed.groupby(cycle):
        origin = pd.Period(f"{year}-09", freq="M")
        blocks.append(as_of_features(observed, origin, targets))

    return pd.concat(blocks).sort_index()


def split_periods(data: pd.DataFrame, labels: pd.Series) -> tuple[dict, dict]:
    dates = data.loc[data["total"].notna(), "periodo"]

    windows = {
        "entrenamiento": dates <= TRAIN_END,
        "validacion": (dates > TRAIN_END) & (dates <= VALID_END),
        "prueba": dates > VALID_END,
    }

    parts = {}
    spans = {}

    for part, observed in windows.items():
        indices = labels.index[observed.loc[labels.index]]

        if indices.empty:
            raise ValueError(f"El periodo de {part} está vacío.")

        parts[part] = indices
        spans[part] = {
            "desde": str(dates.loc[indices].min()),
            "hasta": str(dates.loc[indices].max()),
            "evaluables": len(indices),
            "observados": int(observed.sum()),
            "recintos": int(data.loc[indices, "museo_id"].nunique()),
            "clases": {
                level: int(labels.loc[indices].eq(level).sum())
                for level in LEVELS
            },
        }

    return parts, spans


def _temporal_weights(
    features: pd.DataFrame,
    half_life_months: int,
) -> pd.Series:
    if half_life_months <= 0:
        raise ValueError("La vida media debe ser mayor que cero.")

    months = features["anio"] * 12 + features["mes"]
    age = months.max() - months

    # Reduce el peso a la mitad por cada intervalo de vida media.
    weights = 2.0 ** (-age / half_life_months)

    return weights / weights.mean()


def _fit_candidates(
    x: pd.DataFrame,
    y: pd.Series,
    fit: pd.Index,
    valid: pd.Index,
    *,
    half_life_months: int | None = TEMPORAL_HALF_LIFE_MONTHS,
) -> tuple[str, Pipeline, dict]:
    models = candidates()
    validation = {}

    x_train = x.loc[fit]
    y_train = y.loc[fit]
    x_valid = x.loc[valid]
    y_valid = y.loc[valid]

    weights = None

    if half_life_months is not None:
        weights = _temporal_weights(x_train, half_life_months)

    for name, model in models.items():
        fit_params = {}

        if weights is not None:
            estimator = model.steps[-1][0]
            fit_params[f"{estimator}__sample_weight"] = weights.to_numpy()

        model.fit(x_train, y_train, **fit_params)

        predictions = model.predict(x_valid)
        validation[name] = scores(y_valid, predictions)

    # Selecciona el modelo sin utilizar el conjunto de prueba.
    selected = max(
        models,
        key=lambda name: (
            validation[name]["f1_macro"],
            validation[name]["accuracy"],
        ),
    )

    return selected, models[selected], validation


def train(data: pd.DataFrame) -> tuple[dict, dict]:
    limits = fit_thresholds(data.loc[data["periodo"] <= TRAIN_END])
    features = forecast_examples(data)

    eligible = (
        features["museo_id"].isin(limits.index)
        & features["meses_recientes"].gt(0)
    )

    x = features.loc[eligible]
    y = label(data.loc[x.index], limits)

    parts, spans = split_periods(data, y)

    fit = parts["entrenamiento"]
    valid = parts["validacion"]
    test = parts["prueba"]

    if set(y.loc[fit]) != set(LEVELS):
        raise ValueError("El entrenamiento requiere ejemplos de las tres clases.")

    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(x.loc[fit], y.loc[fit])

    with threadpool_limits(limits=1):
        selected, model, validation = _fit_candidates(
            x,
            y,
            fit,
            valid,
            half_life_months=TEMPORAL_HALF_LIFE_MONTHS,
        )

        test_scores = scores(y.loc[test], model.predict(x.loc[test]))

    # Utiliza la mediana histórica cuando falta el dato estacional.
    seasonal = x["mismo_mes_anterior"].fillna(x["mediana_historica"])

    seasonal_labels = label(
        x[["museo_id"]].assign(total=seasonal),
        limits,
    )

    report = {
        "algoritmo": selected,
        "semilla": SEED,
        "ponderacion_temporal": {
            "vida_media_meses": TEMPORAL_HALF_LIFE_MONTHS,
        },
        "periodos": spans,
        "validacion": validation,
        "prueba": test_scores,
        "referencia_mayoritaria": {
            "validacion": scores(y.loc[valid], baseline.predict(x.loc[valid])),
            "prueba": scores(y.loc[test], baseline.predict(x.loc[test])),
        },
        "referencia_estacional": {
            "validacion": scores(y.loc[valid], seasonal_labels.loc[valid]),
            "prueba": scores(y.loc[test], seasonal_labels.loc[test]),
        },
    }

    return {"modelo": model, "umbrales": limits}, report