import unittest

import pandas as pd

from atlas.artifacts import digest, read_report
from atlas.config import SOURCE
from atlas.processing import process
from atlas.source import DataError, VISITS, read_source, validate
from atlas.statistics import history, summarize, trend


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_source()
        cls.data, cls.audit = process(cls.raw)

    def test_official_source_reconciles(self):
        self.assertEqual(digest(SOURCE.read_bytes()), read_report()["fuente_sha256"])
        self.assertEqual(len(self.raw), 3114)
        for suffix, field in [("nac", "nacionales"), ("ext", "extranjeros")]:
            counts = self.raw[[c for c in VISITS if c.endswith(suffix)]].replace("", pd.NA).astype("Int64")
            self.assertEqual(counts.sum().sum(), self.data[field].sum())
        self.assertEqual(self.data["total"].sum(), 244024020)
        self.assertFalse(self.data.duplicated(["museo_id", "periodo"]).any())
        self.assertEqual(self.audit["incompletos"], 318)
        self.assertEqual(self.audit["ceros_observados"], 4618)

    def test_known_identity_collisions(self):
        data = self.data
        self.assertEqual(data.loc[data["clave_siinah"].eq("4100015"), "museo_id"].nunique(), 2)
        self.assertEqual(data.loc[data["clave_siinah"].eq("2402000"), "museo_id"].nunique(), 2)
        morelos = history(data, museum="morelos/2301000", year=2024)
        self.assertEqual(len(morelos), 12)
        self.assertEqual(morelos["total"].tolist()[:3], [10906, 9382, 12936])
        self.assertEqual(self.audit["claves_recuperadas"], 3)

    def test_zero_missing_and_partial_counts(self):
        raw = self.raw.iloc[:1].copy()
        raw.loc[:, ["enero_nac", "enero_ext", "febrero_nac", "febrero_ext"]] = ["0", "0", "5", ""]
        data, _ = process(raw)
        jan, feb = data.iloc[:2].itertuples()
        self.assertEqual(jan.total, 0)
        self.assertEqual(feb.nacionales, 5)
        self.assertTrue(pd.isna(feb.total))
        self.assertIsNone(summarize(data.iloc[1:2]).visitors)
        self.assertTrue(trend(data.iloc[1:2])["visitantes"].isna().all())

    def test_invalid_fields(self):
        raw = self.raw.iloc[:1]
        for field, value in [("enero_nac", "-1"), ("enero_ext", "2.5"), ("anio", "x"),
                             ("clave_siinah", "23ABC"), ("recinto", " "), ("estado", "")]:
            with self.subTest(field=field), self.assertRaises(DataError):
                validate(raw.assign(**{field: value}))
        with self.assertRaises(DataError):
            validate(raw.drop(columns="abril_ext"))
        with self.assertRaises(DataError):
            process(raw.assign(clave_siinah=""))

    def test_duplicate_and_conflicting_rows(self):
        one = self.raw.iloc[:1]
        rows, count = validate(pd.concat([one, one.assign(_id="987654")], ignore_index=True))
        self.assertEqual((len(rows), count), (1, 1))
        with self.assertRaises(DataError):
            validate(pd.concat([one, one.assign(enero_nac="8")], ignore_index=True))
        with self.assertRaises(DataError):
            process(pd.concat([one, one.assign(_id="987654", enero_nac="8")], ignore_index=True))

    def test_statistics_respect_selection_and_gaps(self):
        rows = history(self.data, museum="aguascalientes/2300100", state="Aguascalientes", year=2026)
        stats = summarize(rows)
        self.assertEqual((stats.complete, stats.missing, stats.museums), (9, 3, 1))
        self.assertEqual(stats.visitors, rows["nacionales"].sum() + rows["extranjeros"].sum())
        chart = trend(rows.iloc[[0, 2]])
        self.assertEqual(len(chart), 3)
        self.assertTrue(pd.isna(chart.iloc[1]["visitantes"]))
