from dataclasses import dataclass
from numbers import Integral

import pandas as pd

from atlas.config import LEVELS
from atlas.features import as_of_features
from atlas.statistics import catalog


@dataclass(frozen=True)
class Prediction:
    state: str
    museum: str
    period: str
    cutoff: str
    level: str
    probabilities: dict[str, float]
    lower: float
    upper: float
    seasonal_median: float | None
    seasonal_months: int


class Forecaster:
    def __init__(self, data: pd.DataFrame, bundle: dict) -> None:
        self.data = data
        self.catalog = catalog(data)
        self.model = bundle["modelo"]
        self.limits = bundle["umbrales"]

        observed = data.loc[data["total"].notna()]
        self.cutoff = observed["periodo"].max()

        recent = observed.loc[
            observed["periodo"] > self.cutoff - 12,
            "museo_id",
        ]

        # Solo se admiten recintos con umbrales válidos e historial reciente.
        eligible = (
            self.catalog.index.isin(self.limits.index)
            & self.catalog.index.isin(recent)
        )

        self.available = self.catalog.loc[eligible]

    @property
    def periods(self) -> pd.PeriodIndex:
        return pd.period_range(self.cutoff + 1, periods=12, freq="M")

    def _validate_selection(
        self, state: str, museum: str, month: int, year: int
    ) -> pd.Period:
        if not isinstance(state, str) or not isinstance(museum, str):
            raise ValueError("El estado y el identificador del museo deben ser texto.")

        if museum not in self.available.index:
            raise ValueError("Selecciona un recinto elegible del estado indicado.")

        if self.available.at[museum, "estado"] != state:
            raise ValueError("Selecciona un recinto elegible del estado indicado.")

        if any(isinstance(value, bool) or not isinstance(value, Integral)
               for value in (month, year)):
            raise ValueError("El mes y el año deben ser enteros.")

        if not 1 <= month <= 12 or year not in self.periods.year:
            raise ValueError("El mes o el año está fuera del horizonte de predicción.")

        period = pd.Period(year=year, month=month, freq="M")

        if period not in self.periods:
            raise ValueError("Selecciona uno de los doce meses posteriores al corte.")

        return period

    def _probabilities(self, features: pd.DataFrame) -> dict[str, float]:
        predicted = self.model.predict_proba(features)[0]

        # Conserva la correspondencia entre las clases y sus probabilidades.
        probabilities = dict(zip(self.model.classes_, predicted, strict=True))

        return {level: float(probabilities[level]) for level in LEVELS}

    def predict(self, state: str, museum: str, month: int, year: int) -> Prediction:
        period = self._validate_selection(state, museum, month, year)

        past = self.data.loc[
            self.data["museo_id"].eq(museum)
            & self.data["periodo"].le(self.cutoff)
        ]

        target = pd.DataFrame([{
            "estado": state,
            "museo_id": museum,
            "periodo": period,
        }])

        features = as_of_features(past, self.cutoff, target)
        probabilities = self._probabilities(features)
        limits = self.limits.loc[museum]

        seasonal = past.loc[past["mes"].eq(month), "total"].dropna()
        seasonal_median = float(seasonal.median()) if not seasonal.empty else None

        return Prediction(
            state=state,
            museum=self.catalog.at[museum, "recinto"],
            period=str(period),
            cutoff=str(self.cutoff),
            level=max(probabilities, key=probabilities.__getitem__),
            probabilities=probabilities,
            lower=float(limits["inferior"]),
            upper=float(limits["superior"]),
            seasonal_median=seasonal_median,
            seasonal_months=len(seasonal),
        )