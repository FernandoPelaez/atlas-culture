import json
import unittest

import httpx

from atlas.groq import (
    FIELDS,
    PREFERRED,
    STATE_INSTRUCTIONS,
    RecommendationError,
    recommend_state,
)


class StateGroqTests(unittest.TestCase):

    def setUp(self):
        self.prediction = {
            "estado": "Aguascalientes",
            "periodo": "2026-10",
            "corte_datos": "2026-09",
            "horizonte_meses": 1,
            "nivel": "Baja",
            "museos": 1,
            "visitas_ultimo_mes": 1114,
            "umbral_baja": 1978.66,
            "probabilidades": {
                "Baja": 0.76,
                "Media o alta": 0.24,
            },
        }

    def test_state_recommendations(self):
        actions = {
            "personal": (
                "Ajustar la coordinación del personal "
                "según la afluencia observada."
            ),
            "actividades": (
                "Reforzar la difusión cultural si "
                "persiste la baja asistencia."
            ),
            "accesibilidad": (
                "Mantener los servicios de atención "
                "accesible en los recintos incluidos."
            ),
        }

        calls = []

        def handler(request):
            calls.append(request.method)

            self.assertEqual(
                request.headers["Authorization"],
                "Bearer simulada",
            )

            if request.method == "GET":
                return httpx.Response(200, json={
                    "data": [{
                        "id": PREFERRED[0],
                        "active": True,
                    }],
                })

            payload = json.loads(request.content)
            messages = payload["messages"]

            self.assertEqual(payload["model"], PREFERRED[0])

            self.assertEqual(
                messages[0]["content"],
                STATE_INSTRUCTIONS,
            )

            self.assertEqual(
                json.loads(messages[1]["content"]),
                self.prediction,
            )

            return httpx.Response(200, json={
                "choices": [{
                    "finish_reason": "stop",
                    "message": {
                        "content": json.dumps(
                            actions,
                            ensure_ascii=False,
                        ),
                    },
                }],
            })

        advice = recommend_state(
            self.prediction,
            "simulada",
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(calls, ["GET", "POST"])
        self.assertEqual(advice.model, PREFERRED[0])
        self.assertEqual(set(advice.actions), set(FIELDS))
        self.assertEqual(advice.actions, actions)

    def test_missing_credentials(self):
        def handler(request):
            self.fail("No debe realizar solicitudes sin credenciales.")

        with self.assertRaisesRegex(
            RecommendationError,
            "GROQ_API_KEY",
        ):
            recommend_state(
                self.prediction,
                "",
                transport=httpx.MockTransport(handler),
            )

    def test_service_unavailability(self):
        def handler(request):
            return httpx.Response(503)

        with self.assertRaisesRegex(
            RecommendationError,
            "no está disponible",
        ):
            recommend_state(
                self.prediction,
                "simulada",
                transport=httpx.MockTransport(handler),
            )


if __name__ == "__main__":
    unittest.main()
