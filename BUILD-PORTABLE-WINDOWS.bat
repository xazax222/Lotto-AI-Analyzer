@echo off
setlocal
cd /d "%~dp0"
set "VARIANT=%~1"
if "%VARIANT%"=="" set "VARIANT=standard"
if /I not "%VARIANT%"=="standard" if /I not "%VARIANT%"=="full" goto fail
if not exist ".venv-build\Scripts\python.exe" py -3.11 -m venv .venv-build || goto fail
".venv-build\Scripts\python.exe" -m pip install -r requirements-ml.txt "pyinstaller>=6.11,<7" || goto fail
if /I "%VARIANT%"=="full" (
  ".venv-build\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu || goto fail
  set "MODELS=all"
) else (
  set "MODELS=ml"
)
".venv-build\Scripts\python.exe" -m unittest discover -s tests -v || goto fail
".venv-build\Scripts\python.exe" ci\build_portable.py --variant %VARIANT% || goto fail
".venv-build\Scripts\python.exe" ci\smoke_portable.py "dist\%VARIANT%\LottoAIAnalyzer\LottoAIAnalyzer.exe" --models %MODELS% || goto fail
echo Portable folder: dist\%VARIANT%\LottoAIAnalyzer
exit /b 0
:fail
echo Build failed. Install Windows x64 Python 3.11 and check the log.
exit /b 1
