import unittest
from copy import deepcopy

import numpy as np
import pandas as pd

from sklearn.metrics import accuracy_score, f1_score
from threadpoolctl import threadpool_limits

from atlas.artifacts import (
    ArtifactError,
    load_model,
    load_monthly,
    load_state_model,
    read_report,
    read_state_report,
)
from atlas.config import LEVELS, STATE_MODEL, TRAIN_END, VALID_END
from atlas.labels import label
from atlas.state_data import monthly_history, state_records
from atlas.state_features import build_features
from atlas.state_prediction import predict_state
from atlas.state_training import STATE_LEVELS, STATE_TEST_END


class StateModelTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.report = read_state_report()
        cls.data = load_monthly(cls.report)
        cls.bundle = load_state_model(cls.report)

        cls.model = cls.bundle["modelo"]
        cls.limits = cls.bundle["umbrales"]
        cls.roster = cls.bundle["museos"]

        cls.cutoff = pd.Period(STATE_TEST_END, freq="M")

        cls.history = monthly_history(
            cls.data,
            cls.roster,
            cls.cutoff,
        )

    def test_model_configuration(self):
        self.assertEqual(len(self.roster), 101)
        self.assertEqual(len(self.limits), 31)
        self.assertEqual(len(self.bundle["variables"]), 25)
        self.assertEqual(self.bundle["horizonte_meses"], 1)
        self.assertEqual(
            set(self.model.classes_),
            set(STATE_LEVELS),
        )

    def test_evaluation_reproduction(self):
        records = state_records(self.history)

        records["museo_id"] = records["estado"]

        targets = records.loc[
            records["total"].notna()
            & records["estado"].isin(self.limits.index)
        ]

        features = build_features(self.history, targets)

        actual = label(
            targets.loc[features.index],
            self.limits,
        )

        actual = actual.where(
            actual.eq(LEVELS[0]),
            STATE_LEVELS[1],
        )

        dates = targets.loc[features.index, "periodo"]

        train_end = pd.Period(TRAIN_END, freq="M")
        valid_end = pd.Period(VALID_END, freq="M")

        periods = {
            "validacion": (
                dates.gt(train_end) & dates.le(valid_end),
                606,
            ),
            "prueba": (
                dates.gt(valid_end) & dates.le(self.cutoff),
                647,
            ),
        }

        for period, (mask, expected) in periods.items():
            with self.subTest(period=period):
                selected = dates.index[mask]
                observed = actual.loc[selected]

                with threadpool_limits(limits=1):
                    predictions = self.model.predict(
                        features.loc[selected]
                    )

                accuracy = accuracy_score(
                    observed,
                    predictions,
                )

                f1 = f1_score(
                    observed,
                    predictions,
                    labels=list(STATE_LEVELS),
                    average="macro",
                    zero_division=0,
                )

                correct = int(
                    np.count_nonzero(
                        observed.to_numpy() == predictions
                    )
                )

                self.assertEqual(len(selected), 744)
                self.assertEqual(correct, expected)
                self.assertGreaterEqual(accuracy, 0.80)

                self.assertAlmostEqual(
                    accuracy,
                    self.report[period]["accuracy"],
                )

                self.assertAlmostEqual(
                    f1,
                    self.report[period]["f1_macro"],
                )

    def test_no_temporal_leakage(self):
        state = self.limits.index[0]
        period = pd.Period(VALID_END, freq="M")

        targets = pd.DataFrame({
            "estado": [state],
            "periodo": pd.PeriodIndex([period], freq="M"),
        })

        modified = self.history.copy()

        # Las observaciones actuales y futuras no deben alterar las variables.
        modified.loc[modified.index >= period, state] = 1000000

        original = build_features(self.history, targets)
        altered = build_features(modified, targets)

        self.assertEqual(len(original), 1)

        pd.testing.assert_frame_equal(original, altered)

    def test_predictions_for_all_states(self):
        for state in self.limits.index:
            with self.subTest(state=state):
                result = predict_state(
                    self.data,
                    self.bundle,
                    state,
                )

                probabilities = result["probabilidades"]

                self.assertEqual(result["estado"], state)
                self.assertEqual(
                    result["periodo"],
                    str(self.cutoff + 1),
                )
                self.assertEqual(result["horizonte_meses"], 1)
                self.assertIn(result["nivel"], STATE_LEVELS)

                self.assertEqual(
                    set(probabilities),
                    set(STATE_LEVELS),
                )

                self.assertAlmostEqual(
                    sum(probabilities.values()),
                    1.0,
                )

                for probability in probabilities.values():
                    self.assertGreaterEqual(probability, 0.0)
                    self.assertLessEqual(probability, 1.0)

    def test_unknown_state(self):
        with self.assertRaises(ValueError):
            predict_state(
                self.data,
                self.bundle,
                "Entidad inexistente",
            )

    def test_incomplete_month(self):
        state = self.limits.index[0]

        museums = self.roster.loc[
            self.roster["estado"].eq(state)
        ]

        museum = museums["museo_id"].iloc[0]

        modified = self.data.copy()

        mask = (
            modified["museo_id"].eq(museum)
            & modified["periodo"].eq(self.cutoff)
        )

        self.assertTrue(mask.any())

        modified.loc[mask, "total"] = pd.NA

        with self.assertRaisesRegex(
            ValueError,
            "datos completos",
        ):
            predict_state(
                modified,
                self.bundle,
                state,
            )

    def test_artifact_integrity(self):
        report = deepcopy(self.report)

        report["sha256"][STATE_MODEL.name] = "0" * 64

        with self.assertRaises(ArtifactError):
            load_state_model(report)

    def test_original_model_compatibility(self):
        original = load_model(read_report())

        self.assertEqual(
            set(original["modelo"].classes_),
            set(LEVELS),
        )


if __name__ == "__main__":
    unittest.main()
