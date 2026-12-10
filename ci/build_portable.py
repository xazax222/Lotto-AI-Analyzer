"""Build Windows x64 one-folder portable packages using the active Python."""
import argparse
import platform
import subprocess
import sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--variant",choices=["standard","full"],required=True)
    args=parser.parse_args()
    if sys.platform!="win32" or platform.architecture()[0]!="64bit":
        raise SystemExit("Use 64-bit Windows Python to build a Windows executable.")
    root=Path(__file__).resolve().parents[1]
    command=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--console",
             "--name","LottoAIAnalyzer","--add-data","static:static",
             "--collect-all","xgboost","--copy-metadata","scikit-learn",
             "--distpath",f"dist/{args.variant}","--workpath",f"build/{args.variant}",
             "--specpath",f"build/{args.variant}"]
    if args.variant=="standard":
        command+=["--exclude-module","torch"]
    command+=["app.py"]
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
        "Experimental research, not a gambling advantage. No real archive is bundled.\n"
        "Unsigned build: verify its origin before launching.\n"
        "Standard: RF/XGBoost; Full: RF/XGBoost/LSTM CPU.\n",
        encoding="utf-8")
    print(bundle)


if __name__=="__main__":
    main()
