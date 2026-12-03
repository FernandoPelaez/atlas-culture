import pandas as pd

from atlas.config import MONTHS
from atlas.source import DataError, key_text, validate


def identify(rows: pd.DataFrame) -> pd.DataFrame:
    rows = rows.copy()

    state = rows["estado"].map(key_text)
    name = rows["recinto"].map(key_text)

    identities = rows[["clave_siinah"]].assign(state=state, name=name)
    known = identities.loc[identities["clave_siinah"].ne("")]
    codes = known.groupby(["state", "name"])["clave_siinah"].unique()

    # Recupera claves ausentes únicamente cuando la identidad es inequívoca.
    missing = rows.index[rows["clave_siinah"].eq("")]

    for index in missing:
        matches = codes.get((state.at[index], name.at[index]), [])

        if len(matches) != 1:
            raise DataError("No se pudo resolver una clave SIINAH ausente de forma unívoca.")

        rows.at[index, "clave_siinah"] = matches[0]

    rows["museo_id"] = state + "/" + rows["clave_siinah"]

    # Distingue los recintos de Hidalgo que comparten una clave SIINAH.
    hidalgo = rows["museo_id"].eq("hidalgo/2402000")
    rows.loc[hidalgo, "museo_id"] += "/" + name[hidalgo]

    return rows


def _resolve_overlaps(monthly: pd.DataFrame) -> pd.DataFrame:
    keys = ["museo_id", "anio", "mes"]
    overlap = monthly.duplicated(keys, keep=False)

    if not overlap.any():
        return monthly

    paired = monthly.loc[overlap]

    known_overlap = (
        paired["museo_id"].eq("morelos/2301000")
        & paired["anio"].eq(2024)
    )

    if not known_overlap.all():
        raise DataError("Dos filas representan el mismo museo y periodo. Revisa el origen.")

    resolved = []

    for _, group in paired.groupby(keys):
        counts = group[["nacionales", "extranjeros"]]
        nonzero = counts.gt(0).any(axis=1)

        if len(group) != 2 or counts.isna().any().any() or nonzero.sum() > 1:
            raise DataError("Las series de Morelos se solapan o están incompletas.")

        # Reconcilia el cambio de nombre del recinto sin duplicar visitantes.
        selected = group.loc[nonzero] if nonzero.any() else group
        resolved.append(selected.iloc[:1])

    return pd.concat(
        [monthly.loc[~overlap], *resolved],
        ignore_index=True,
    )


def _to_monthly(rows: pd.DataFrame) -> pd.DataFrame:
    keys = ["museo_id", "estado", "clave_siinah", "recinto", "anio"]
    months = []

    for month, name in enumerate(MONTHS, 1):
        columns = {
            f"{name}_nac": "nacionales",
            f"{name}_ext": "extranjeros",
        }

        records = rows[[*keys, *columns]].rename(columns=columns)
        months.append(records.assign(mes=month))

    monthly = pd.concat(months, ignore_index=True)
    monthly = _resolve_overlaps(monthly)

    # El total permanece ausente si alguno de los conteos está incompleto.
    monthly["total"] = monthly["nacionales"] + monthly["extranjeros"]

    dates = pd.to_datetime({
        "year": monthly["anio"],
        "month": monthly["mes"],
        "day": 1,
    })

    monthly["periodo"] = dates.dt.to_period("M")

    return monthly.sort_values(["periodo", "museo_id"]).reset_index(drop=True)


def _quality_summary(
    monthly: pd.DataFrame,
    original_count: int,
    validated_count: int,
    duplicates: int,
    missing_codes: int,
) -> dict:
    complete = monthly["total"].notna()

    return {
        "filas_originales": original_count,
        "duplicados_exactos": duplicates,
        "claves_recuperadas": missing_codes,
        "solapamientos_resueltos": validated_count * 12 - len(monthly),
        "estados": monthly["estado"].nunique(),
        "recintos": monthly["museo_id"].nunique(),
        "periodos_recinto": len(monthly),
        "completos": int(complete.sum()),
        "incompletos": int((~complete).sum()),
        "ceros_observados": int(monthly["total"].eq(0).sum()),
        "faltantes_nacionales": int(monthly["nacionales"].isna().sum()),
        "faltantes_extranjeros": int(monthly["extranjeros"].isna().sum()),
        "primer_observado": str(monthly.loc[complete, "periodo"].min()),
        "ultimo_observado": str(monthly.loc[complete, "periodo"].max()),
    }


def process(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    valid, duplicates = validate(raw)
    missing_codes = int(valid["clave_siinah"].eq("").sum())

    rows = identify(valid)
    monthly = _to_monthly(rows)

    audit = _quality_summary(
        monthly,
        original_count=len(raw),
        validated_count=len(rows),
        duplicates=duplicates,
        missing_codes=missing_codes,
    )

    return monthly, audit