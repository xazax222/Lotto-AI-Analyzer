@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  set "PY=python"
) else (
  set "PY=py -3"
)
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -c "import numpy, scipy" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
)
".venv\Scripts\python.exe" app.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Nie udalo sie uruchomic. Zainstaluj Python 3.11 lub nowszy i sprawdz polaczenie z Internetem.
pause
exit /b 1
