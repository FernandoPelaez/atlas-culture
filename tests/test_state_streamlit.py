import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from atlas.config import ROOT
from atlas.groq import Advice, RecommendationError


class StateScreenTests(unittest.TestCase):

    def setUp(self):
        self.app = AppTest.from_file(
            str(ROOT / "app.py"),
            default_timeout=30,
        ).run()

        self.assert_screen()

        self.app.button(
            key="welcome_explore_button"
        ).click().run()

        self.assert_screen()

        self.app.button(
            key="navigation_prediction"
        ).click().run()

        self.assert_screen()

        self.app.selectbox(
            key="prediction_mode"
        ).select("Por entidad federativa").run()

        self.assert_screen()

    def assert_screen(self):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def generate_prediction(self):
        self.app.button(
            key="predecir_estatal"
        ).click().run()

        self.assert_screen()
        self.assertEqual(len(self.app.get("progress")), 2)

        return self.app.session_state["resultado_estatal"]

    @patch("ui.state_predictions.groq_key", return_value="")
    def test_prediction_without_credentials(self, _key):
        result = self.generate_prediction()[1]

        self.assertEqual(result["periodo"], "2026-10")

        self.assertTrue(any(
            metric.label == "Exactitud"
            and metric.value == "86.96%"
            for metric in self.app.metric
        ))

        self.assertTrue(any(
            "El servicio de recomendaciones no está configurado."
            in item.value
            for item in self.app.info
        ))

        self.assertFalse(any(
            button.key == "solicitar_consejos_estatal"
            for button in self.app.button
        ))

    @patch("ui.state_predictions.groq_key", return_value="simulada")
    @patch("ui.state_predictions.recommend_state")
    def test_state_recommendations(self, service, _key):
        previous = self.generate_prediction()

        service.return_value = Advice(
            "modelo-de-prueba",
            {
                "personal": "Coordinar los recursos disponibles.",
                "actividades": "Reforzar la difusión cultural.",
                "accesibilidad": "Mantener la atención accesible.",
            },
        )

        self.app.button(
            key="solicitar_consejos_estatal"
        ).click().run()

        self.assert_screen()

        service.assert_called_once_with(
            previous[1],
            "simulada",
        )

        self.assertTrue(any(
            "Coordinar los recursos disponibles." in item.value
            for item in self.app.markdown
        ))

        self.assertIn(
            "consejos_estatales",
            self.app.session_state,
        )

        self.assertEqual(
            self.app.session_state["resultado_estatal"],
            previous,
        )

        self.assertEqual(len(self.app.get("progress")), 2)

    @patch("ui.state_predictions.groq_key", return_value="simulada")
    @patch("ui.state_predictions.recommend_state")
    def test_recommendation_failure_preserves_prediction(
        self, service, _key
    ):
        previous = self.generate_prediction()

        service.side_effect = RecommendationError(
            "Groq no está disponible."
        )

        self.app.button(
            key="solicitar_consejos_estatal"
        ).click().run()

        self.assert_screen()
        service.assert_called_once()

        self.assertTrue(any(
            "Groq no está disponible." in item.value
            for item in self.app.warning
        ))

        self.assertNotIn(
            "consejos_estatales",
            self.app.session_state,
        )

        self.assertEqual(
            self.app.session_state["resultado_estatal"],
            previous,
        )

        self.assertEqual(len(self.app.get("progress")), 2)

    @patch("ui.state_predictions.groq_key", return_value="")
    def test_selection_invalidates_result(self, _key):
        self.generate_prediction()

        # Simula recomendaciones almacenadas para la selección anterior.
        self.app.session_state["consejos_estatales"] = Advice(
            "modelo-de-prueba",
            {"personal": "Revisar la planificación."},
        )

        self.app.selectbox(
            key="estado_pred_estatal"
        ).select_index(1).run()

        self.assert_screen()

        self.assertNotIn(
            "resultado_estatal",
            self.app.session_state,
        )

        self.assertNotIn(
            "consejos_estatales",
            self.app.session_state,
        )

        self.assertFalse(self.app.get("progress"))


if __name__ == "__main__":
    unittest.main()
