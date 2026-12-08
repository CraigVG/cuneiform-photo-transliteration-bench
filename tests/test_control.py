import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"scripts"), str(ROOT/"harness")]
from no_reading_control import template_predictions


class ControlTests(unittest.TestCase):
    def test_dev_leave_one_out_and_test_only_dev_examples(self):
        rows = [dict(id=f"d{i}",tier="A",split="dev",images=[{"file":"ignored.jpg"}]) for i in range(3)]
        rows.append(dict(id="t",tier="A",split="test",images=[{"file":"unread.jpg"}]))
        dev = {r["id"]:{"lines":{"obverse":[r["id"]]}} for r in rows if r["split"]=="dev"}
        pred, source = template_predictions(rows, dev)
        self.assertTrue(all(i != source[i] for i in dev))
        self.assertIn(source["t"], dev)
        self.assertEqual(pred["t"], dev[source["t"]]["lines"])


if __name__ == "__main__":
    unittest.main()
