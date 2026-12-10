"""Build Windows x64 one-folder portable packages using the active Python."""
import argparse
import platform
import subprocess
import sys
from pathlib import Path


def build_command(root, variant):
    """Use absolute source paths: PyInstaller resolves datas relative to its spec."""
    root=Path(root).resolve()
    for asset in ("app.py","static/index.html","static/style.css","static/ui.js"):
        if not (root/asset).is_file():
            raise FileNotFoundError(f"Missing portable build input: {root/asset}")
    build_dir=root/"build"/variant
    command=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--console",
             "--name","LottoAIAnalyzer","--add-data",f"{root/'static'}:static",
             "--collect-all","xgboost","--copy-metadata","scikit-learn",
             "--distpath",str(root/"dist"/variant),"--workpath",str(build_dir),
             "--specpath",str(build_dir)]
    if variant=="standard":
        command+=["--exclude-module","torch"]
    command+=[str(root/"app.py")]
    return command


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--variant",choices=["standard","full"],required=True)
    args=parser.parse_args()
    if sys.platform!="win32" or platform.architecture()[0]!="64bit":
        raise SystemExit("Use 64-bit Windows Python to build a Windows executable.")
    root=Path(__file__).resolve().parents[1]
    command=build_command(root,args.variant)
    subprocess.run(command,cwd=root,check=True)
    bundle=root/"dist"/args.variant/"LottoAIAnalyzer"
    (bundle/"PORTABLE-README.txt").write_text(
        "Lotto AI Analyzer 1.1.0\n"
        f"Variant: {args.variant}\n"
        "Unzip the entire folder, then launch LottoAIAnalyzer.exe.\n"
        "Keep _internal alongside the EXE. No Python installation or Ollama needed.\n"
        "Data and reports are stored in data/ next to the executable.\n"
        "The browser connects to 127.0.0.1:8765. Close the console or press Ctrl+C to stop.\n"
        "Internet is needed only for archive downloads; manual TXT/CSV import works offline.\n"
        "Experimental research, not a gambling advantage.\n"
        "GitHub portable builds include a dated public archive in data/ when successfully validated.\n"
        "See data/ARCHIVE-INFO.txt for provenance and the last draw; local builds may have no archive.\n"
        "Unsigned build: verify its origin before launching.\n"
        "Standard: RF/XGBoost; Full: RF/XGBoost/LSTM CPU.\n",
        encoding="utf-8")
    print(bundle)


if __name__=="__main__":
    main()
