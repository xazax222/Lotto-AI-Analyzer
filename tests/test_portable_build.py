"""Regression test for the portable build's spec-relative static path."""
import tempfile
import unittest
from pathlib import Path
from ci.build_portable import build_command


class TestPortableBuild(unittest.TestCase):
    def make_inputs(self, root):
        (root/"static").mkdir(parents=True)
        for name in ("app.py","static/index.html","static/style.css","static/ui.js"):
            (root/name).write_text("fixture",encoding="utf-8")

    def test_absolute_sources_when_spec_is_elsewhere(self):
        with tempfile.TemporaryDirectory(prefix="portable path with spaces ") as tmp:
            root=Path(tmp).resolve()
            self.make_inputs(root)
            for variant in ("standard","full"):
                with self.subTest(variant=variant):
                    cmd=build_command(root,variant)
                    source,dest=cmd[cmd.index("--add-data")+1].rsplit(":",1)
                    self.assertTrue(Path(source).is_absolute())
                    self.assertEqual(Path(source),root/"static")
                    self.assertTrue(Path(source).is_dir())
                    self.assertEqual(dest,"static")
                    spec=Path(cmd[cmd.index("--specpath")+1])
                    self.assertEqual(spec,root/"build"/variant)
                    self.assertEqual(spec/Path(source),root/"static")
                    self.assertEqual(Path(cmd[-1]),root/"app.py")
                    self.assertEqual(Path(cmd[cmd.index("--distpath")+1]),root/"dist"/variant)
                    self.assertEqual("--exclude-module" in cmd,variant=="standard")
                    if variant=="standard":
                        self.assertEqual(cmd[cmd.index("--exclude-module")+1],"torch")

    def test_missing_asset_fails_before_invoking_pyinstaller(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            self.make_inputs(root)
            (root/"static"/"ui.js").unlink()
            with self.assertRaisesRegex(FileNotFoundError,"ui.js"):
                build_command(root,"full")


if __name__=="__main__":
    unittest.main()
