"""Exact combinatorics, chronology, error handling, and report isolation."""
import itertools
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app
import core
import system_analysis as sa


class TestSystemAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=app.synthetic(420)
        cls.source={"kind":"demo"}

    def test_catalog_exact(self):
        for size,count in zip(range(7,13),(7,28,84,210,462,924)):
            with self.subTest(size=size):
                info=sa.info(size)
                self.assertEqual(info["combinations"],count)
                self.assertEqual(info["cost_pln"],5*count)
                self.assertEqual(info["cost_plus_pln"],6*count)
                p=info["probabilities"]
                self.assertAlmostEqual(sum(p),1)
                self.assertAlmostEqual(p[6],count/math.comb(49,6))
                self.assertAlmostEqual(sum(h*v for h,v in enumerate(p)),6*size/49)
                for j in range(7):
                    self.assertAlmostEqual(sum(p[h]*sa.combination_counts(size,h)[j] for h in range(7)),count*core.PMF[j])
        for bad in (6,13,7.0,"7",True):
            with self.assertRaises(ValueError):
                sa.info(bad)

    def test_prize_tiers_match_enumeration(self):
        for size in sa.SIZES:
            combinations=list(itertools.combinations(range(size),6))
            for hits in range(7):
                reference=[0]*7
                for numbers in combinations:
                    reference[sum(n<hits for n in numbers)]+=1
                self.assertEqual(sa.combination_counts(size,hits),reference)
        self.assertEqual(sa.combination_counts(7,4)[3:],[4,3,0,0])

    def test_walk_forward_and_holdout_independence(self):
        result=sa.analyze(self.rows,self.source,8,50,50,41)
        self.assertEqual(result["validation_range"],[self.rows[-100][1],self.rows[-51][1]])
        self.assertEqual(result["test_range"],[self.rows[-50][1],self.rows[-1][1]])
        self.assertEqual(len(result["models"]),7)
        self.assertTrue(result["all_requested_models_ok"])
        self.assertEqual(result["selected_on_validation"],max(result["models"][1:],key=lambda m:m["validation"]["mean_hits"])["name"])
        for m in result["models"]:
            self.assertEqual(len(set(m["experimental_set"])),8)
            self.assertTrue(all(1<=n<=49 for n in m["experimental_set"]))
            self.assertEqual(sum(m["test"]["hits_hist"]),50)
            self.assertEqual(sum(m["test"]["combinations_by_hits"]),50*28)
        changed=list(self.rows[:-50])+[(i,d,sorted(50-n for n in ns)) for i,d,ns in self.rows[-50:]]
        again=sa.analyze(changed,self.source,8,50,50,41)
        self.assertEqual(result["selected_on_validation"],again["selected_on_validation"])
        self.assertEqual([m["validation"] for m in result["models"]],[m["validation"] for m in again["models"]])

    def test_optional_model_failure(self):
        with patch.object(core,"ml_scores",side_effect=ImportError("optional fixture")):
            r=sa.analyze(self.rows,self.source,7,50,50,41,["Random Forest"])
        self.assertFalse(r["all_requested_models_ok"])
        self.assertIn("Random Forest",r["errors"][0])
        self.assertEqual(len(r["models"]),7)

    def test_report_and_state_isolation(self):
        r=sa.analyze(self.rows,self.source,7,50,50,41)
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"last-system-report.json"
            sa.write_report(target,r)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["system_analysis"],r)
            target.write_text("existing report",encoding="utf-8")
            single,benchmark={"single":1},{"benchmark":1}
            state={"rows":self.rows,"source":self.source,"result":single,"benchmark":benchmark,
                   "system_result":None,"system_revision":0}
            with patch.object(app,"STATE",state),patch.object(app,"DATA",Path(d)),patch.object(sa,"analyze",return_value=r):
                app.system_job(7,50,50,41,[])
            self.assertIs(state["result"],single)
            self.assertIs(state["benchmark"],benchmark)
            self.assertIs(state["system_result"],r)
            self.assertEqual(state["system_revision"],1)
            self.assertEqual(target.read_text(encoding="utf-8"),"existing report")
