import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "harness")]
import run_openrouter as runner
from common import load


class Budget:
    def reserve(self, ceiling):
        return True

    def finish(self, ceiling, model, track, split, row, result):
        self.result = result


class Response:
    status_code = 200

    def __init__(self, body, status_code=200):
        self.status_code=status_code
        self.text = json.dumps(body, ensure_ascii=False)

    def json(self):
        return json.loads(self.text)


class AttemptTests(unittest.TestCase):
    def call(self, body, expected_text=None, status_code=200):
        model = {"id": "test/model", "context_length": 1000, "pricing": {}, "top_provider": {}}
        row = {"id": "T1", "images": []}
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "ROOT", Path(tmp)), \
                patch.object(runner, "inputs", return_value=[]), \
                patch.object(runner.requests, "post", return_value=Response(body,status_code)):
            result = runner.call(model, "main", "dev", row, Budget(), {})
            artifacts = list((Path(tmp) / "attempts").glob("*/*/*.raw.json"))
            self.assertEqual(len(artifacts), 1)
            saved = load(artifacts[0])
            self.assertEqual(saved["raw_response_text"], Response(body).text if expected_text is None else expected_text)
            self.assertEqual(saved["status"], result["status"])
            self.assertEqual(saved["id"], "T1")
            self.assertNotIn("reserved_usd", saved)  # not a second billing receipt
            return result

    def test_rejected_call_has_raw(self):
        r=self.call({"error":{"message":"No route"}},status_code=404)
        self.assertEqual(r["status"],"rejected")
        self.assertEqual(r["cost_usd"],0)

    def test_transport_error_has_null_raw_checkpoint(self):
        model = {"id":"test/model","context_length":1000,"pricing":{},"top_provider":{}}
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner,"ROOT",Path(tmp)), \
                patch.object(runner,"inputs",return_value=[]), \
                patch.object(runner.requests,"post",side_effect=runner.requests.Timeout):
            r=runner.call(model,"main","dev",{"id":"T1","images":[]},Budget(),{})
            raw=load(next((Path(tmp)/"attempts").glob("*/*/*.raw.json")))
            self.assertEqual(r["status"],"billing_unknown")
            self.assertIsNone(raw["raw_response_text"])
            self.assertEqual(raw["status"],r["status"])

    def test_credit_floor(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner,"ROOT",Path(tmp)), patch.object(runner,"LEDGER",Path(tmp)/"spend.csv"):
            budget=runner.Budget(D("47"))
            for bad_credit in (None,D("1.99")):
                with self.assertRaises(ValueError):
                    budget.restrict_credit(bad_credit)
            budget.restrict_credit(D("2.16"))
            self.assertEqual(budget.cap,D(".16"))
            self.assertFalse(budget.reserve(D(".16")))
            self.assertTrue(budget.reserve(D(".03")))

    def test_live_credit_floor_blocks_new_reservations(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "ROOT", Path(tmp)), patch.object(runner, "LEDGER", Path(tmp)/"spend.csv"):
            budget=runner.Budget(D("48"))
            budget.restrict_credit(D("50"), {"Authorization":"test"})
            with patch.object(runner,"available_credit",return_value=D("1.99")):
                self.assertFalse(budget.reserve(D("0.01")))
                self.assertTrue(budget.halted)

    def test_output_reservation_remains_conservative_for_known_exception(self):
        model={"id":"x-ai/grok-4.7","context_length":1000,"top_provider":{"max_completion_tokens":10000},
               "pricing":{"prompt":"0.000001","completion":"0.000002"}}
        self.assertEqual(runner.upper(model,{"images":[]}),D("0.021"))
        model["id"]="openai/gpt-6.2-astra"
        self.assertEqual(runner.upper(model,{"images":[]}),D("0.005096"))

    def test_success_raw_even_when_unparseable(self):
        r = self.call({"choices": [{"message": {"content": "Unstructured output"}, "finish_reason":"stop"}], "usage": {"cost": 0.001}})
        self.assertEqual(r["status"], "unparseable")

    def test_refused_raw(self):
        r = self.call({"choices": [{"message": {"content": None, "refusal":"Cannot assist"}}], "usage": {"cost": 0.001}})
        self.assertEqual(r["status"], "refused")

    def test_raw_key_redaction(self):
        body = {"choices":[{"message":{"content":"example test-only-value"}}],"usage":{"cost":0.001}}
        with patch.dict(os.environ, {"OPENROUTER_API_KEY":"test-only-value"}):
            r = self.call(body, Response(body).text.replace("test-only-value", "[REDACTED]"))
        self.assertEqual(r["raw_output"], "example [REDACTED]")

    def test_billing_unknown_raw(self):
        r = self.call({"choices": [{"message": {"content": "full text"}}]})
        self.assertEqual(r["status"], "billing_unknown")

    def test_parsed_empty_scores_zero(self):
        r = self.call({"choices": [{"message": {"content": '{"obverse":[]}'}}], "usage": {"cost": 0.001}})
        self.assertEqual(r["status"], "parsed")
        self.assertEqual(r["lines"], {"obverse":[]})


if __name__ == "__main__":
    unittest.main()
