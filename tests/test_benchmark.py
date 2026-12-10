"""Multi-seed correctness, failure accounting and separation from single runs."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app
import core
import research


class TestMultiSeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=app.synthetic(420)
        cls.source={"kind":"demo"}

    def test_seed_plan(self):
        for count in (5,10,20,50):
            seeds=research.seed_plan(41,count)
            self.assertEqual(seeds,list(range(41,41+count)))
            self.assertEqual(len(set(seeds)),count)
        self.assertEqual(research.seed_plan(2**31-2,5),[2**31-2,2**31-1,0,1,2])
        for seed,count in [(-1,5),(2**31,5),(41,4),(41,True),(41,5.0)]:
            with self.assertRaises(ValueError):
                research.seed_plan(seed,count)

    def test_aggregation_and_chronology(self):
        result=research.multi_seed(self.rows,self.source,50,50,41,5)
        self.assertEqual(result["seeds"],[41,42,43,44,45])
        self.assertEqual(result["completed_runs"],5)
        self.assertTrue(result["all_requested_models_ok"])
        self.assertEqual(result["data_sha256"],core.metadata(self.rows)["sha256"])
        self.assertEqual(result["validation_range"],[self.rows[-100][1],self.rows[-51][1]])
        self.assertEqual(result["test_range"],[self.rows[-50][1],self.rows[-1][1]])
        self.assertEqual([m["name"] for m in result["models"]],core.BASE)
        for m in result["models"]:
            values=[v["test_mean"] for r in result["runs"] for v in r["models"] if v["name"]==m["name"]]
            self.assertEqual(m["successful_seeds"],5)
            self.assertEqual(m["test"],research.dispersion(values))
            self.assertEqual(m["above_reference_count"],sum(v>36/49 for v in values))
        single=research.analyze(self.rows,self.source,50,50,41)
        for model in single["models"]:
            m=next(m for m in result["runs"][0]["models"] if m["name"]==model["name"])
            self.assertEqual(m["test_mean"],model["test"]["mean"])
            self.assertEqual(m["validation_mean"],model["validation"]["mean"])
        self.assertNotIn("best_seed",result)
        self.assertEqual(sum(m["selected_on_validation_count"] for m in result["models"]),5)
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"benchmark.json"
            research.write_benchmark(target,result)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["benchmark"],result)

    def test_failed_models_have_explicit_denominators(self):
        real=research.analyze
        def fake(rows,source,holdout,validation,seed,models,progress):
            r=real(rows,source,holdout,validation,seed,[],None)
            r["errors"]=["Random Forest: unavailable"]
            r["all_requested_models_ok"]=False
            return r
        with patch.object(research,"analyze",side_effect=fake):
            r=research.multi_seed(self.rows,self.source,50,50,41,5,["Random Forest"])
        m=next(m for m in r["models"] if m["name"]=="Random Forest")
        self.assertEqual(m["successful_seeds"],0)
        self.assertEqual(m["failed_seeds"],5)
        self.assertIsNone(m["test"]["mean"])
        self.assertIsNone(m["above_reference_fraction"])
        self.assertFalse(r["all_requested_models_ok"])
        self.assertEqual(len(r["errors"]),5)

    def test_benchmark_job_does_not_replace_single_or_demo_disk_report(self):
        single={"existing":True}
        sentinel={"completed_runs":5}
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"last-benchmark.json"
            target.write_text("previous real report",encoding="utf-8")
            state={"rows":self.rows,"source":self.source,"result":single,
                   "benchmark":None,"benchmark_revision":0}
            with patch.object(app,"STATE",state),patch.object(app,"DATA",Path(d)), \
                 patch.object(research,"multi_seed",return_value=sentinel):
                app.benchmark_job(50,50,41,5,[])
                self.assertIs(state["result"],single)
                self.assertIs(state["benchmark"],sentinel)
                self.assertEqual(state["benchmark_revision"],1)
                self.assertEqual(target.read_text(encoding="utf-8"),"previous real report")
