import pandas as pd

from numpy.typing import ArrayLike
from sklearn.metrics import accuracy_score, classification_report
from sklearn.metrics import confusion_matrix, f1_score
from atlas.config import LEVELS


def scores(actual: pd.Series, predicted: ArrayLike) -> dict:
    accuracy = accuracy_score(actual, predicted)

    # El promedio macro asigna la misma importancia a las tres clases.
    f1_macro = f1_score(
        actual,
        predicted,
        labels=LEVELS,
        average="macro",
        zero_division=0,
    )

    matrix = confusion_matrix(actual, predicted, labels=LEVELS)

    report = classification_report(
        actual,
        predicted,
        labels=LEVELS,
        output_dict=True,
        zero_division=0,
    )

    return {
        "accuracy": float(accuracy),
        "f1_macro": float(f1_macro),
        "orden_clases": list(LEVELS),
        "matriz_confusion": matrix.tolist(),
        "por_clase": report,
    }