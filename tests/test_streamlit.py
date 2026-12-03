import unittest
from unittest.mock import patch

import pandas as pd

from streamlit.testing.v1 import AppTest

from atlas.config import MONTHS, ROOT
from atlas.groq import Advice, RecommendationError


class ScreenTests(unittest.TestCase):

    def setUp(self):
        self.app = AppTest.from_file(
            str(ROOT / "app.py"),
            default_timeout=30,
        ).run()

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def open(self, screen, title):
        # Comprueba cada transición de navegación.
        if self.app.session_state["public_screen"] == "welcome":
            self.app.button(
                key="welcome_explore_button"
            ).click().run()

            self.assertFalse(self.app.exception)
            self.assertFalse(self.app.error)

        if self.app.session_state["public_screen"] != screen:
            self.app.button(
                key=f"navigation_{screen}"
            ).click().run()

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

        self.assertEqual(
            self.app.session_state["public_screen"],
            screen,
        )

        self.assertEqual(self.app.title[0].value, title)

    def generate_prediction(self):
        self.open("prediction", "Predicción de afluencia")

        self.app.button(key="predecir").click().run()

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertEqual(len(self.app.get("progress")), 3)

        return self.app.session_state["resultado"]

    def assert_prediction_preserved(self, previous):
        current = self.app.session_state["resultado"]

        self.assertEqual(current[0], previous[0])

        self.assertEqual(
            current[1].level,
            previous[1].level,
        )

        self.assertEqual(
            current[1].probabilities,
            previous[1].probabilities,
        )

        self.assertEqual(len(self.app.get("progress")), 3)
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def test_navigation_dashboard_and_records(self):
        self.assertEqual(
            self.app.session_state["public_screen"],
            "welcome",
        )

        self.assertEqual(
            self.app.button(key="welcome_explore_button").label,
            "Explorar plataforma",
        )

        self.open("analysis", "Análisis de asistencia")

        self.assertEqual(len(self.app.metric), 3)
        self.assertEqual(len(self.app.get("plotly_chart")), 1)

        self.open("records", "Registros históricos")

        self.assertEqual(len(self.app.dataframe), 1)

        selector = self.app.selectbox(key="records_month")

        self.assertGreater(len(selector.options), 1)

        selector.select_index(1).run()

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

        month = self.app.selectbox(key="records_month").value
        records = self.app.dataframe[0].value

        self.assertFalse(records.empty)

        self.assertTrue(
            records["Mes"].eq(
                MONTHS[int(month) - 1].capitalize()
            ).all()
        )

        self.app.button(key="navigation_welcome").click().run()

        self.assertEqual(
            self.app.session_state["public_screen"],
            "welcome",
        )

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def test_historical_missing_values(self):
        rows = pd.DataFrame({
            "estado": ["Entidad de prueba"],
            "recinto": ["Museo de prueba"],
            "anio": [2026],
            "mes": [9],
            "nacionales": pd.array([pd.NA], dtype="Int64"),
            "extranjeros": pd.array([pd.NA], dtype="Int64"),
            "total": pd.array([pd.NA], dtype="Int64"),
        })

        # Aísla los datos simulados de la pantalla de registros.
        with patch("ui.historical.filters") as filters:
            filters.render.return_value = rows

            self.open("records", "Registros históricos")

            records = self.app.dataframe[0].value

            self.assertEqual(len(records), 1)

            self.assertTrue(
                pd.isna(records["Total de visitantes"].iloc[0])
            )

            self.assertTrue(any(
                "Los valores faltantes no representan cero" in item.value
                for item in self.app.caption
            ))

            filters.render.assert_called()

            self.assertFalse(self.app.exception)
            self.assertFalse(self.app.error)

    @patch("ui.predictions.groq_key", return_value="")
    def test_prediction_without_credentials(self, _key):
        self.generate_prediction()

        self.assertTrue(any(
            "El servicio de recomendaciones no está configurado."
            in item.value
            for item in self.app.info
        ))

        self.assertFalse(any(
            button.key == "solicitar_consejos"
            for button in self.app.button
        ))

        self.app.selectbox(key="anio_pred").select(2027).run()

        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertFalse(self.app.get("progress"))
        self.assertNotIn("resultado", self.app.session_state)

    @patch("ui.predictions.groq_key", return_value="simulada")
    @patch("ui.predictions.recommend")
    def test_advice_preserves_prediction(self, service, _key):
        previous = self.generate_prediction()

        service.return_value = Advice(
            "modelo-de-prueba",
            {"personal": "Revisar la demanda."},
        )

        self.app.button(
            key="solicitar_consejos"
        ).click().run()

        service.assert_called_once()

        self.assertTrue(any(
            "Revisar la demanda." in item.value
            for item in self.app.markdown
        ))

        self.assertIn("consejos", self.app.session_state)

        self.assert_prediction_preserved(previous)

    @patch("ui.predictions.groq_key", return_value="simulada")
    @patch("ui.predictions.recommend")
    def test_advice_failure_preserves_prediction(self, service, _key):
        previous = self.generate_prediction()

        # Un fallo de Groq no debe eliminar la predicción.
        service.side_effect = RecommendationError(
            "Groq no está disponible."
        )

        self.app.button(
            key="solicitar_consejos"
        ).click().run()

        service.assert_called_once()

        self.assertTrue(any(
            "Groq no está disponible." in item.value
            for item in self.app.warning
        ))

        self.assertNotIn("consejos", self.app.session_state)

        self.assert_prediction_preserved(previous)


if __name__ == "__main__":
    unittest.main()
