import re
import unicodedata
from pathlib import Path

import pandas as pd

from atlas.config import MONTHS, SOURCE

VISITS = [f"{month}_{origin}" for month in MONTHS for origin in ("nac", "ext")]
SCHEMA = ["_id", "anio", "estado", "clave_siinah", "recinto", *VISITS]


class DataError(ValueError):
    """Indica inconsistencias en los datos de origen."""


def clean_text(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    normalized = normalized.replace("\x93", "“").replace("\x94", "”")

    return " ".join(normalized.split())


def key_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    plain = normalized.encode("ascii", "ignore").decode()

    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def read_source(path: Path = SOURCE) -> pd.DataFrame:
    # Conserva los campos vacíos y los identificadores durante la lectura.
    return pd.read_csv(
        path,
        encoding="utf-8-sig",
        dtype="string",
        keep_default_na=False,
    )


def _validate_schema(raw: pd.DataFrame) -> None:
    if raw.empty or set(raw.columns) != set(SCHEMA) or len(raw.columns) != len(SCHEMA):
        raise DataError("El CSV está vacío o sus columnas difieren del esquema del INAH.")


def _validate_identity(rows: pd.DataFrame) -> None:
    for field in ("estado", "recinto"):
        rows[field] = rows[field].map(clean_text)

        if rows[field].eq("").any():
            raise DataError(f"Falta un valor obligatorio de {field}.")

    patterns = {
        "_id": r"[0-9]+",
        "anio": r"[0-9]{4}",
        "clave_siinah": r"(?:[0-9]{7})?",
    }

    for field, pattern in patterns.items():
        rows[field] = rows[field].str.strip()

        if not rows[field].str.fullmatch(pattern).all():
            raise DataError(f"Formato incorrecto en {field}.")

    rows["anio"] = rows["anio"].astype(int)

    if not rows["anio"].between(1900, 2100).all():
        raise DataError("Año fuera de rango.")


def _validate_visits(rows: pd.DataFrame) -> None:
    for field in VISITS:
        values = rows[field].str.strip()

        if not values.str.fullmatch(r"[0-9]*").all():
            raise DataError(f"{field} contiene un conteo inválido.")

        # Mantiene la diferencia entre ausencia de información y cero visitantes.
        rows[field] = values.replace("", pd.NA).astype("Int64")


def _remove_duplicates(rows: pd.DataFrame) -> pd.DataFrame:
    rows = rows.drop_duplicates()

    # Los identificadores contradictorios requieren revisar la fuente original.
    if rows["_id"].duplicated().any():
        raise DataError("Un identificador de fila corresponde a registros contradictorios.")

    return rows.drop_duplicates(subset=SCHEMA[1:])


def validate(raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    _validate_schema(raw)

    rows = raw[SCHEMA].astype("string").fillna("").copy()

    _validate_identity(rows)
    _validate_visits(rows)

    rows = _remove_duplicates(rows)
    duplicates = len(raw) - len(rows)

    return rows.copy(), duplicates