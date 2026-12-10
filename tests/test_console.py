"""Regression tests for Polish console output under a legacy Windows code page."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import app


class TestConsole(unittest.TestCase):
    def test_legacy_redirected_streams(self):
        for encoding in ("cp1252","ascii"):
            with self.subTest(encoding=encoding):
                with io.TextIOWrapper(io.BytesIO(),encoding=encoding,errors="strict") as stdout, \
                     io.TextIOWrapper(io.BytesIO(),encoding=encoding,errors="strict") as stderr:
                    with patch.object(sys,"stdout",stdout), patch.object(sys,"stderr",stderr):
                        app.configure_console()
                        print("Bayes (cała historia)",flush=True)
                        print("Częstość",file=sys.stderr,flush=True)
                    self.assertEqual(stdout.buffer.getvalue().decode("utf-8"),"Bayes (cała historia)"+os.linesep)
                    self.assertEqual(stderr.buffer.getvalue().decode("utf-8"),"Częstość"+os.linesep)

    def test_research_cli_under_cp1252(self):
        root=Path(app.__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder:
            report=Path(folder)/"raport.json"
            env={**os.environ,"PYTHONIOENCODING":"cp1252:strict","PYTHONUTF8":"0"}
            proc=subprocess.run([sys.executable,str(root/"app.py"),"--research","--demo",
                                 "--validation","50","--holdout","50","--models","base",
                                 "--strict-models","--report",str(report)],
                                cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                timeout=60,check=False)
            output=proc.stdout.decode("utf-8",errors="replace")
            self.assertEqual(proc.returncode,0,output)
            self.assertIn("Bayes (cała historia)",output)
            self.assertIn("Częstość",output)
            result=json.loads(report.read_text(encoding="utf-8"))["backtest"]
            self.assertEqual(len(result["models"]),7)
            self.assertTrue(result["all_requested_models_ok"])


if __name__=="__main__":
    unittest.main()
