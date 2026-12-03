from copy import deepcopy
import unittest

import numpy as np
import pandas as pd

from atlas.artifacts import ArtifactError, load_model, load_monthly, read_report
from atlas.config import LEVELS, TRAIN_END
from atlas.features import as_of_features
from atlas.labels import fit_thresholds, label
from atlas.prediction import Forecaster
from atlas.training import train


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read_report()
        cls.data = load_monthly(cls.report)
        cls.service = Forecaster(cls.data, load_model(cls.report))

    def test_rules_and_ties(self):
        limits = pd.DataFrame({"inferior": [10], "superior": [20]}, index=["x"])
        rows = pd.DataFrame({"museo_id": ["x"] * 6, "total": [0, 10, 11, 20, 21, 100]})
        self.assertEqual(label(rows, limits).tolist(), ["Baja", "Baja", "Media", "Media", "Alta", "Alta"])
        zeros = pd.DataFrame({"museo_id": ["x"] * 30, "total": [0] * 30})
        self.assertTrue(fit_thresholds(zeros).empty)
        self.assertTrue(fit_thresholds(rows).empty)

    def test_future_values_cannot_change_origin_features(self):
        origin = pd.Period(TRAIN_END, freq="M")
        data = self.data.loc[self.data["museo_id"].eq("aguascalientes/2300100")].copy()
        targets = data.loc[data["periodo"].between(origin + 1, origin + 12)]
        before = as_of_features(data, origin, targets)
        data.loc[data["periodo"] > origin, "total"] = 1234567
        pd.testing.assert_frame_equal(before, as_of_features(data, origin, targets.assign(total=999)))
        pd.testing.assert_frame_equal(fit_thresholds(self.data[self.data["periodo"] <= origin]), self.service.limits)

    def test_exports_reproduce_real_training_and_metrics(self):
        bundle, report = train(self.data)
        self.assertEqual(report["algoritmo"], self.report["algoritmo"])
        self.assertEqual(report["prueba"], self.report["prueba"])
        self.assertEqual(report["validacion"], self.report["validacion"])
        splits = report["periodos"]
        self.assertLess(splits["entrenamiento"]["hasta"], splits["validacion"]["desde"])
        self.assertLess(splits["validacion"]["hasta"], splits["prueba"]["desde"])
        matrix = np.array(report["prueba"]["matriz_confusion"])
        self.assertEqual(matrix.sum(), splits["prueba"]["evaluables"])
        self.assertAlmostEqual(matrix.trace() / matrix.sum(), report["prueba"]["accuracy"])
        self.assertSetEqual(set(bundle["modelo"].classes_), set(LEVELS))

    def test_real_probabilities_and_mapping(self):
        service = self.service
        for target in (service.periods[0], service.periods[-1]):
            result = service.predict("Aguascalientes", "aguascalientes/2300100", target.month, target.year)
            self.assertEqual(list(result.probabilities), list(LEVELS))
            self.assertAlmostEqual(sum(result.probabilities.values()), 1)
            self.assertTrue(all(0 <= p <= 1 for p in result.probabilities.values()))
            self.assertEqual(result.level, max(result.probabilities, key=result.probabilities.get))
            self.assertEqual(result.period, str(target))

    def test_reject_invalid_prediction_inputs(self):
        for state, museum, month, year in [
            ("Jalisco", "aguascalientes/2300100", 10, 2026), ("Jalisco", "inexistente", 10, 2026),
            ("Aguascalientes", "aguascalientes/2300100", 1, 2026),
            ("Aguascalientes", "aguascalientes/2300100", 10, 2027),
            ("Aguascalientes", "aguascalientes/2300100", True, 2027),
            ("Aguascalientes", "aguascalientes/2300100", 13, 2026),
        ]:
            with self.subTest(values=(state, museum, month, year)), self.assertRaises(ValueError):
                self.service.predict(state, museum, month, year)

    def test_reject_unverified_model(self):
        report = deepcopy(self.report)
        report["sha256"]["modelo.pkl"] = "incorrecto"
        with self.assertRaises(ArtifactError):
            load_model(report)
        report["versiones"]["scikit-learn"] = "0"
        with self.assertRaises(ArtifactError):
            load_model(report)
