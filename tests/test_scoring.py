import collections
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from scoring import metrics, score, tokens


def accuracy(ref, pred):
    return metrics(score(ref, pred, collections.Counter()))["sign_accuracy"]


class ScorerConventionTests(unittest.TestCase):
    def test_gold_scores_perfectly(self):
        key = json.loads((ROOT / "data/keys/main.json").read_text())
        counts = collections.Counter()
        for item in key.values():
            counts.update(score(item["lines"], item["lines"], collections.Counter()))
        self.assertEqual(metrics(counts)["sign_accuracy"], 1.0)

    def test_accented_vowels_are_index_2_and_3(self):
        self.assertEqual(tokens("ú-ul i-šá-ra-ak", False), tokens("u2-ul i-sza2-ra-ak", False))
        self.assertEqual(tokens("É.GAL ù dù", False), tokens("e2-gal u3 du3", False))
        self.assertEqual(accuracy({"obverse": ["u2-ul e2-gal"]}, {"obverse": ["ú-ul é-gal"]}), 1.0)

    def test_accent_with_explicit_index_is_left_alone(self):
        self.assertEqual(tokens("dú3", False), ("dú3",))

    def test_superscript_determinatives(self):
        self.assertEqual(tokens("ᵈutu ur-ᵈnanna larsaᵏⁱ", False), tokens("{d}utu ur-{d}nanna larsa{ki}", False))
        self.assertEqual(tokens("ᵍⁱˢ̌tukul", False), tokens("{gisz}tukul", False))

    def test_all_half_bracket_styles_are_stripped(self):
        plain = tokens("ka-ta a lugal", False)
        for line in ("⸢ka⸣-ta {⸢}a{⸣} ⸢lugal⸣", "⌈ka⌉-ta {⌈}a{⌉} ⌈lugal⌉", "˹ka˺-ta {˹}a{˺} ˹lugal˺"):
            self.assertEqual(tokens(line, False), plain)

    def test_accented_gold_still_matches_itself_and_ascii(self):
        ref = {"obverse": ["ú-wa-at-te-ni É-ri"]}
        self.assertEqual(accuracy(ref, ref), 1.0)
        self.assertEqual(accuracy(ref, {"obverse": ["u2-wa-at-te-ni e2-ri"]}), 1.0)

    def test_reading_conventions_that_remain_distinct(self):
        # Numeral units and sign-value choices are part of the edition's reading, by design.
        self.assertLess(accuracy({"obverse": ["2(disz) udu"]}, {"obverse": ["2 udu"]}), 1.0)
        self.assertLess(accuracy({"obverse": ["{gesz}tukul"]}, {"obverse": ["{gisz}tukul"]}), 1.0)


if __name__ == "__main__":
    unittest.main()
