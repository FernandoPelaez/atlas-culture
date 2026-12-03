from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Summary:
    visitors: int | None
    complete: int
    missing: int
    museums: int
    median: float | None


def catalog(data: pd.DataFrame) -> pd.DataFrame:
    ordered = data.sort_values("periodo", kind="stable")

    # Conserva la información más reciente de cada recinto.
    museums = ordered.drop_duplicates("museo_id", keep="last")
    museums = museums.set_index("museo_id")[["estado", "recinto"]]

    return museums.sort_values(["estado", "recinto"])


def history(
    data: pd.DataFrame,
    *,
    state: str | None = None,
    museum: str | None = None,
    year: int | None = None,
) -> pd.DataFrame:
    filters = {
        "estado": state,
        "museo_id": museum,
        "anio": year,
    }

    result = data

    for column, value in filters.items():
        if value is not None:
            result = result.loc[result[column].eq(value)]

    return result.sort_values(["periodo", "museo_id"])


def summarize(rows: pd.DataFrame) -> Summary:
    values = rows["total"].dropna()
    complete = len(values)

    # Los registros faltantes no se consideran como cero visitantes.
    return Summary(
        visitors=int(values.sum()) if complete else None,
        complete=complete,
        missing=len(rows) - complete,
        museums=rows["museo_id"].nunique(),
        median=float(values.median()) if complete else None,
    )


def trend(rows: pd.DataFrame) -> pd.DataFrame:
    totals = rows.groupby("periodo")["total"].sum(min_count=1)
    totals = totals.rename("visitantes")

    if not totals.empty:
        # Conserva los periodos sin información en la serie mensual.
        periods = pd.period_range(
            start=totals.index.min(),
            end=totals.index.max(),
            freq="M",
            name="periodo",
        )

        totals = totals.reindex(periods)

    output = totals.reset_index()
    output["periodo"] = output["periodo"].dt.to_timestamp()

    return output