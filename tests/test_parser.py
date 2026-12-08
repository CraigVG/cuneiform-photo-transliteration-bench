import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness"))
from bench import normalized, read_prediction
from scoring import score, index, metrics


class ParserTests(unittest.TestCase):
    def test_fenced_json(self):
        self.assertEqual(normalized(' ```JSON\n{"obverse":["a-na"]}\n``` '), {"obverse": ["a-na"]})

    def test_first_valid_face_object_in_commentary(self):
        raw = 'I found {"confidence": 0.3}. Here is my reading: {"obverse":["a-na"]} Then {"obverse":["wrong"]}.'
        self.assertEqual(normalized(raw), {"obverse": ["a-na"]})

    def test_face_aliases_and_lines(self):
        raw = json.dumps({"Obv.": {"lines": ["1. 2(disz) udu", "2) a-na"]}, "Rev": ["3. ki ta"], "lower_edge": ["ignore me"]})
        self.assertEqual(normalized(raw), {"obverse": ["2(disz) udu", "a-na"], "reverse": ["ki ta"]})

    def test_columns_in_order(self):
        raw = json.dumps({"obverse": {"columns": {"I": {"lines": ["1. a"]}, "II": ["2. b"]}}, "reverse": []})
        self.assertEqual(normalized(raw), {"obverse": ["a", "b"], "reverse": []})

    def test_face_named_column_arrays(self):
        raw = json.dumps({"obverse_columns": [["a"], ["b"]], "reverse": {"column_1": ["c"], "column_2": ["d"]}})
        self.assertEqual(normalized(raw), {"obverse": ["a", "b"], "reverse": ["c", "d"]})

    def test_line_numbered_text(self):
        self.assertEqual(normalized("Obverse:\n1. a-na\n2. {d}utu\nReverse:\n3) ki"), {"obverse": ["a-na", "{d}utu"], "reverse": ["ki"]})

    def test_numbered_lines_preserve_numerals(self):
        self.assertEqual(normalized('{"obverse":["1. 3(disz) udu","2(disz) sila3","1/2 ma-na"]}'), {"obverse": ["3(disz) udu", "2(disz) sila3", "1/2 ma-na"]})

    def test_atf_equivalence(self):
        ref = {"obverse": ["szum₂ s,al t,ab h u₃ {d}utu"]}
        pred = normalized('{"obverse":["šum2 ṣal ṭab ḫ u3 ｛d｝utu"]}')
        self.assertEqual(metrics(score(ref, pred, index([ref])))["sign_accuracy"], 1)

    def test_reject_unrelated_json(self):
        with self.assertRaises(ValueError):
            normalized('{"translation":["this is not a reading"]}')

    def test_refusal_status_and_valid_empty(self):
        from response_parser import parse_response
        self.assertEqual(parse_response("I cannot read the tablet from these photographs.").status, "refused")
        self.assertEqual(parse_response('{"obverse":[],"reverse":[]}').status, "parsed")
        self.assertEqual(parse_response('{"obverse":[],"reverse":[]}').lines, {"obverse": [], "reverse": []})
        self.assertEqual(parse_response('{"obverse":["a-na').status, "unparseable")
        self.assertEqual(parse_response(None).status, "unparseable")

    def test_unicode_signs_flagged_without_guessing_readings(self):
        from response_parser import parse_response
        result = parse_response('{"obverse":["𒀭𒌓"]}')
        self.assertEqual(result.status, "parsed")
        self.assertTrue(result.unicode_signs)
        self.assertEqual(result.lines, {"obverse": ["𒀭𒌓"]})
        ref = {"obverse": ["{d}utu"]}
        self.assertEqual(metrics(score(ref, result.lines, index([ref])))["sign_accuracy"], 0)

    def test_offline_scorer_separates_statuses(self):
        ref={"obverse":["a-na"]}
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"T1.json"
            for status,lines,accuracy in (
                ("parsed",{"obverse":["a-na"]},1),
                ("parsed",{"obverse":[]},0),
                ("refused",{"obverse":["a-na"]},0),
                ("unparseable",{"obverse":["a-na"]},0),
            ):
                path.write_text(json.dumps({"id":"T1","status":status,"lines":lines}))
                prediction,_,scored_status=read_prediction(path,{"id":"T1"})
                self.assertEqual(scored_status,status)
                self.assertEqual(metrics(score(ref,prediction,index([ref])))["sign_accuracy"],accuracy)

    def test_structured_content_and_explicit_refusal(self):
        from response_parser import parse_response
        self.assertEqual(parse_response([{"type":"text","text":'{"reverse":["a"]}'}]).lines, {"reverse":["a"]})
        self.assertEqual(parse_response(None, refusal="Provider refused.").status, "refused")
        self.assertEqual(parse_response('{"obverse":["a"]}', refusal="Provider refused.").status, "refused")


if __name__ == "__main__":
    unittest.main()
