import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "harness")]
from report_coverage import parse_summary


class CoverageTests(unittest.TestCase):
    def test_distinguishes_unknown_legacy_failures_from_known_refusals(self):
        records = [
            dict(status="ok", lines={"obverse":["a"]}),
            dict(status="empty", lines={}),
            dict(status="invalid"),
            dict(status="invalid", raw_output="I cannot read this tablet."),
            dict(status="invalid", raw_output='Reading: {"obverse":["a"]}'),
            dict(status="invalid", raw_output='{"obverse":["a"'),
            dict(status="parsed", parser_version="1.1", lines={"obverse":["𒀭"]}, unicode_signs=True, raw_output='{"obverse":["𒀭"]}'),
            dict(status="rejected"),
        ]
        stats = parse_summary(records)
        self.assertEqual(stats["model_responses"], 7)
        self.assertEqual(stats["parsed"], 4)
        self.assertEqual(stats["parsed_empty"], 1)
        self.assertEqual(stats["refused"], 1)
        self.assertEqual(stats["unparseable"], 1)
        self.assertEqual(stats["legacy_unknown"], 1)
        self.assertEqual(stats["legacy_invalid_recovered"], 1)
        self.assertEqual(stats["unicode_signs"], 1)
        self.assertEqual(stats["raw_retained"], 4)
        self.assertAlmostEqual(stats["parse_rate"], 4/7)
        self.assertAlmostEqual(stats["refusal_rate"], 1/7)

    def test_rate_undefined_for_no_responses(self):
        stats = parse_summary([dict(status="rejected")])
        self.assertIsNone(stats["parse_rate"])
        self.assertIsNone(stats["refusal_rate"])
