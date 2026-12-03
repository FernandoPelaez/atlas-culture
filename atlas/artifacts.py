import hashlib
import json
import os
import pickle

from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from atlas.config import (
    ARTIFACTS,
    MODEL,
    MONTHLY,
    REPORT,
    STATE_MODEL,
    STATE_REPORT,
)

RUNTIME_PACKAGES = ("scikit-learn", "pandas", "numpy", "scipy")


class ArtifactError(RuntimeError):
    """Indica que los artefactos requieren revisión o regeneración."""


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _replace(path: Path, content: bytes) -> None:
    temp_path = None

    try:
        with NamedTemporaryFile(dir=ARTIFACTS, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(content)

        # Evita dejar archivos parcialmente escritos.
        os.replace(temp_path, path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _report_bytes(report: dict, checksums: dict) -> bytes:
    metadata = {
        **report,
        "versiones": {
            name: version(name)
            for name in RUNTIME_PACKAGES
        },
        "sha256": checksums,
    }

    content = json.dumps(
        metadata,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )

    return (content + "\n").encode("utf-8")


def save(data: pd.DataFrame, bundle: dict, report: dict) -> None:
    ARTIFACTS.mkdir(exist_ok=True)

    csv_bytes = data.to_csv(index=False, lineterminator="\n").encode("utf-8")
    model_bytes = pickle.dumps(bundle, protocol=5)

    checksums = {
        MONTHLY.name: digest(csv_bytes),
        MODEL.name: digest(model_bytes),
    }

    report_bytes = _report_bytes(report, checksums)

    _replace(MONTHLY, csv_bytes)
    _replace(MODEL, model_bytes)

    # Publica el informe al final para verificar la integridad.
    _replace(REPORT, report_bytes)


def save_state(
    bundle: dict,
    report: dict,
    monthly_report: dict,
) -> None:
    ARTIFACTS.mkdir(exist_ok=True)

    monthly_bytes = _verified(MONTHLY, monthly_report)
    model_bytes = pickle.dumps(bundle, protocol=5)

    checksums = {
        MONTHLY.name: digest(monthly_bytes),
        STATE_MODEL.name: digest(model_bytes),
    }

    report_bytes = _report_bytes(report, checksums)

    # El modelo estatal conserva sus propios artefactos.
    _replace(STATE_MODEL, model_bytes)
    _replace(STATE_REPORT, report_bytes)


def read_report(*, path: Path | None = None) -> dict:
    path = REPORT if path is None else path

    try:
        report = json.loads(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise ArtifactError(
            "Falta el informe de evaluación o está dañado."
        ) from exc

    if not isinstance(report, dict):
        raise ArtifactError(
            "El informe de evaluación tiene un formato inválido."
        )

    return report


def _verified(
    path: Path,
    report: dict,
    *,
    rebuild: str = "python -m atlas.build",
) -> bytes:
    message = (
        "Los artefactos no coinciden con el informe local. "
        f"Ejecuta {rebuild}."
    )

    try:
        content = path.read_bytes()
        expected = report["sha256"][path.name]
    except (OSError, KeyError, TypeError) as exc:
        raise ArtifactError(message) from exc

    if digest(content) != expected:
        raise ArtifactError(message)

    return content


def load_monthly(report: dict) -> pd.DataFrame:
    types = {
        "clave_siinah": "string",
        "museo_id": "string",
        "nacionales": "Int64",
        "extranjeros": "Int64",
        "total": "Int64",
    }

    content = _verified(MONTHLY, report)
    data = pd.read_csv(BytesIO(content), dtype=types)

    data["periodo"] = pd.PeriodIndex(data["periodo"], freq="M")

    return data


def load_model(
    report: dict,
    *,
    path: Path | None = None,
    rebuild: str = "python -m atlas.build",
) -> dict:
    path = MODEL if path is None else path
    versions = report.get("versiones", {})

    if not isinstance(versions, dict):
        raise ArtifactError(
            "El informe contiene versiones inválidas."
        )

    for name in RUNTIME_PACKAGES:
        if version(name) != versions.get(name):
            raise ArtifactError(
                "Instala las versiones de requirements.txt "
                "o vuelve a entrenar."
            )

    content = _verified(path, report, rebuild=rebuild)

    # Solo deserializa modelos confiables generados por el proyecto.
    return pickle.loads(content)


def read_state_report() -> dict:
    return read_report(path=STATE_REPORT)


def load_state_model(report: dict) -> dict:
    # Comprueba que el modelo corresponde a los datos mensuales vigentes.
    _verified(
        MONTHLY,
        report,
        rebuild="python -m atlas.state_build",
    )

    return load_model(
        report,
        path=STATE_MODEL,
        rebuild="python -m atlas.state_build",
    )
