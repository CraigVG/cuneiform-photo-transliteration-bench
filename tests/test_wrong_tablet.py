import collections,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"harness"))
from wrong_tablet import wrong_tablet,paired_change

class TestWrongTablet(unittest.TestCase):
    def test_gold_and_identity_exclusion(self):
        refs={str(i):{"obverse":[s]} for i,s in enumerate(["a","ba","ka","ta"])}
        groups={"0":"A","1":"A","2":"B","3":"B"}
        result=wrong_tablet(refs,refs,groups,collections.Counter(),bootstrap=100)
        self.assertEqual((result["own"],result["wrong"],result["gap"],result["gap_ci95"]),(1,0,1,[1,1]))
        self.assertEqual(result["wrong_pairs"],4)
    def test_identical_genre_template_has_no_signal(self):
        refs={"1":{"obverse":["a a"]},"2":{"obverse":["a ba"]},"3":{"obverse":["ka"]}}
        preds={i:{"obverse":["a"]} for i in refs}
        groups={i:"A" for i in refs}
        result=wrong_tablet(refs,preds,groups,collections.Counter(),bootstrap=100)
        self.assertEqual(result["gap"],0)
        self.assertEqual(result["gap_ci95"],[0,0])
        self.assertEqual(paired_change(result,result,bootstrap=100)["gap_change_ci95"],[0,0])
    def test_no_cross_genre_or_singleton(self):
        refs={"1":{"obverse":["a"]},"2":{"obverse":["ba"]}}
        with self.assertRaises(ValueError):wrong_tablet(refs,refs,{"1":"A","2":"B"},collections.Counter())
    def test_accuracy_is_ratio_of_counts_not_tablet_average(self):
        refs={"1":{"obverse":["a"]},"2":{"obverse":["ba ba ba"]}}
        preds={"1":refs["1"],"2":{}}
        r=wrong_tablet(refs,preds,{"1":"A","2":"A"},collections.Counter(),bootstrap=10)
        self.assertEqual(r["own"],.25)
        self.assertEqual(r["wrong"],0)
if __name__=="__main__":unittest.main()
