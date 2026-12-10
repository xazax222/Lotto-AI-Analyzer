"""Offline fixtures exercise snapshot validation, never published as real data."""
import hashlib
import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
import core
from ci.prepare_archive import write_snapshot


class TestArchiveSnapshot(unittest.TestCase):
    def fixture(self):
        start=date(1957,1,27)
        return [(i+1,(start+timedelta(days=i)).isoformat(),[1,2,3,4,5,6]) for i in range(1000)]

    def test_roundtrip(self):
        rows=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"data"
            meta=write_snapshot(rows,core.URL,target)
            raw=(target/"lotto.csv").read_bytes()
            manifest=json.loads((target/"source.json").read_text(encoding="utf-8"))
            self.assertEqual(core.parse_archive(raw),rows)
            self.assertEqual(meta["count"],1000)
            self.assertEqual(manifest["sha256"],hashlib.sha256(raw).hexdigest())
            self.assertEqual(manifest["source"]["url"],core.URL)
            self.assertTrue(manifest["source"]["snapshot"])
            self.assertFalse(manifest["source"]["officially_cross_checked"])

    def test_incomplete_or_unexpected_source_is_not_written(self):
        rows=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"data"
            for bad,url in [(rows[:20],core.URL),(rows[:2]+rows[3:]+[(1001,"1960-01-01",[1,2,3,4,5,6])],core.URL),(rows,"https://invalid.example/")]:
                with self.subTest(count=len(bad),url=url):
                    with self.assertRaises(ValueError):
                        write_snapshot(bad,url,target)
                    self.assertFalse(target.exists())
