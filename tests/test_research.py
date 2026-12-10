import json
import tempfile
import unittest
from pathlib import Path
import core
import research
from app import synthetic


class TestResearch(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(research.holm([.01, .04, .03]), [.03, .06, .06])
        self.assertEqual(research.holm([]), [])

    def test_audit_distinguishes_demo(self):
        a = research.audit(synthetic(500), {"kind":"demo"})
        self.assertFalse(a["complete_numbering_from_1957"])
        self.assertFalse(a["officially_cross_checked"])
        self.assertEqual(a["source"]["kind"], "demo")

    def test_report_and_unchanged_core(self):
        rows = synthetic(500)
        plain = core.backtest(rows, 50, 50, 41)
        result = research.analyze(rows, {"kind":"demo"}, 50, 50, 41)
        self.assertEqual(result["selected"], plain["selected"])
        self.assertEqual(result["signal"], plain["signal"])
        self.assertEqual(result["data_sha256"], core.metadata(rows)["sha256"])
        self.assertTrue(result["all_requested_models_ok"])
        self.assertGreaterEqual(result["elapsed_seconds"], 0)
        for actual, expected in zip(result["models"], plain["models"]):
            self.assertEqual(actual["test_hits"], expected["test_hits"])
            self.assertEqual(actual["next"], expected["next"])
            if actual["name"] != "Losowy":
                self.assertGreaterEqual(actual["test"]["p_holm"], actual["test"]["p"])
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)/"report.json"
            research.write_report(target,result,core.statistics(rows))
            loaded = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(loaded["backtest"]["data_audit"]["source"]["kind"], "demo")
