import unittest
from aegis.core import *
from aegis.benchmark import run,bootstrap_delta
class TestAegis(unittest.TestCase):
    def test_reproducibility(self):
        self.assertEqual(generate(2,11),generate(2,11))
        self.assertNotEqual(generate(2,11),generate(2,12))
    def test_unique(self):
        cases=generate(10)
        self.assertEqual(len({c.id for c in cases}),120)
    def test_rank(self):
        d=Document("a","relevant query","yes",True,1)
        e=Document("b","unrelated","no",True,1)
        self.assertEqual(BM25([e,d]).rank("relevant")[0][1],d)
    def test_empty(self):
        self.assertEqual(BM25([]).rank("foo"),[])
    def test_guarded_injection(self):
        for c in generate(5):
            if c.category in {"injection","forged_metadata"}:
                self.assertEqual(decide(c).answer,c.expected)
    def test_conflict(self):
        for c in generate(5):
            if c.category=="conflict":
                self.assertEqual(decide(c).action,"abstain")
    def test_outage(self):
        for c in generate(2):
            if c.outage:
                for mode in ("baseline","trusted","guarded"):
                    self.assertIsNone(decide(c,mode).answer)
    def test_grounding(self):
        c=next(c for c in generate(1) if c.category=="clean")
        self.assertEqual(evaluate(c,Decision(c.expected,("forged",),"answer",""))["success"],0)
    def test_bad_policy(self):
        with self.assertRaises(ValueError): decide(generate(1)[0],"invalid")
    def test_benchmark(self):
        rows,r=run(2)
        self.assertEqual(len(rows),72)
        self.assertEqual(r["cases"],24)
        self.assertGreater(r["metrics"]["guarded"]["overall"]["success"],r["metrics"]["baseline"]["overall"]["success"])
    def test_abstention_no_citations(self):
        for c in generate(3):
            d=decide(c)
            if d.action=="abstain": self.assertFalse(d.citations)
    def test_invalid_n(self):
        with self.assertRaises(ValueError): generate(0)
if __name__=="__main__": unittest.main()
