import pandas as pd

from atlas.config import MIN_MONTHS


def select_roster(
    data: pd.DataFrame,
    cutoff: pd.Period,
) -> pd.DataFrame:
    training = data.loc[
        data["periodo"].le(cutoff)
        & data["total"].notna()
    ]

    counts = training.groupby("museo_id")["total"].count()

    recent = training.loc[
        training["periodo"].gt(cutoff - 12),
        "museo_id",
    ]

    eligible = counts.index[
        counts.ge(MIN_MONTHS)
        & counts.index.isin(recent)
    ]

    roster = training.loc[
        training["museo_id"].isin(eligible),
        ["museo_id", "estado"],
    ].drop_duplicates()

    if roster.empty:
        raise ValueError("No existen museos elegibles.")

    if roster["museo_id"].duplicated().any():
        raise ValueError(
            "Existen museos asociados a múltiples entidades."
        )

    return roster


def monthly_history(
    data: pd.DataFrame,
    roster: pd.DataFrame,
    end: pd.Period,
) -> pd.DataFrame:
    observed = data.loc[data["periodo"].le(end)]
    sizes = roster.groupby("estado").size()

    panel = observed.merge(
        roster,
        on=["museo_id", "estado"],
        how="inner",
        validate="many_to_one",
    )

    if panel.duplicated(["museo_id", "periodo"]).any():
        raise ValueError("Existen registros mensuales duplicados.")

    aggregated = panel.groupby(
        ["estado", "periodo"],
        as_index=False,
    ).agg(
        total=("total", "sum"),
        observados=("total", "count"),
    )

    aggregated["esperados"] = aggregated["estado"].map(sizes)

    # Evita interpretar registros faltantes como cero visitantes.
    aggregated["total"] = aggregated["total"].where(
        aggregated["observados"].eq(aggregated["esperados"])
    )

    calendar = pd.period_range(
        observed["periodo"].min(),
        end,
        freq="M",
    )

    history = (
        aggregated.pivot(
            index="periodo",
            columns="estado",
            values="total",
        )
        .reindex(index=calendar, columns=sizes.index)
        .astype(float)
    )

    history.index.name = "periodo"

    return history


def state_records(history: pd.DataFrame) -> pd.DataFrame:
    return history.reset_index().melt(
        id_vars="periodo",
        var_name="estado",
        value_name="total",
    )