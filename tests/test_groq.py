import json
import unittest

import httpx

from atlas.groq import RecommendationError, chat_candidates, recommend
from atlas.prediction import Prediction

RESULT = Prediction("Puebla", "Museo de prueba", "2026-10", "2026-09", "Media",
                    {"Baja": 0.2, "Media": 0.5, "Alta": 0.3}, 100, 350, 210, 12)
ACTIONS = {"personal": "Preparar relevos según la demanda observada.",
           "actividades": "Ofrecer horarios flexibles para grupos locales.",
           "accesibilidad": "Revisar con el personal las rutas accesibles."}


class GroqTests(unittest.TestCase):
    def test_discovery_filters_retired_audio_and_moderation(self):
        candidates = chat_candidates({"data": [{"id": "qwen/instruct"}, {"id": "familia-nueva/chat"}, {"id": "llama-guard"},
                                              {"id": "whisper-large"}, {"id": "llama-old", "active": False}]})
        self.assertEqual(candidates, ["familia-nueva/chat", "qwen/instruct"])

    def test_model_fallback_and_grounded_request(self):
        calls = []

        def respond(request):
            self.assertEqual(request.headers["Authorization"], "Bearer ejemplo")
            if request.method == "GET":
                self.assertEqual(request.url.path, "/openai/v1/models")
                return httpx.Response(200, json={"data": [{"id": "llama-a"}, {"id": "llama-b"}]})
            self.assertEqual(request.url.path, "/openai/v1/chat/completions")
            body = json.loads(request.content)
            payload = json.loads(body["messages"][1]["content"])
            self.assertEqual(payload["probabilities"], RESULT.probabilities)
            self.assertEqual(payload["level"], RESULT.level)
            calls.append(body["model"])
            if len(calls) == 1:
                return httpx.Response(404)
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop",
                                  "message": {"content": json.dumps(ACTIONS)}}]})

        result = recommend(RESULT, "ejemplo", transport=httpx.MockTransport(respond))
        self.assertEqual((calls, result.model, result.actions), (["llama-a", "llama-b"], "llama-b", ACTIONS))

    def test_auth_rate_limit_and_unavailability(self):
        for status in (401, 429, 503):
            with self.subTest(status=status), self.assertRaises(RecommendationError) as ctx:
                recommend(RESULT, "ejemplo", transport=httpx.MockTransport(lambda _: httpx.Response(status)))
            self.assertNotIn("ejemplo", str(ctx.exception))
        with self.assertRaises(RecommendationError):
            recommend(RESULT, "")

    def test_timeout(self):
        def timeout(request):
            raise httpx.ReadTimeout("tiempo agotado", request=request)

        with self.assertRaisesRegex(RecommendationError, "tiempo"):
            recommend(RESULT, "ejemplo", transport=httpx.MockTransport(timeout))

    def test_rejects_missing_models_and_malformed_replies(self):
        for reply in [{"choices": []}, {"choices": [{"finish_reason": "length"}]},
                      {"choices": [{"finish_reason": "stop", "message": {"content": "texto libre"}}]},
                      {"choices": [{"finish_reason": "stop", "message": {"content":
                          json.dumps({**ACTIONS, "personal": "Llegarán 900 visitantes."})}}]}]:
            def respond(request):
                payload = {"data": [{"id": "llama-text"}]} if request.method == "GET" else reply
                return httpx.Response(200, json=payload)
            with self.subTest(reply=reply), self.assertRaises(RecommendationError):
                recommend(RESULT, "ejemplo", transport=httpx.MockTransport(respond))
        with self.assertRaisesRegex(RecommendationError, "modelo activo"):
            recommend(RESULT, "ejemplo", transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"data": []})))
