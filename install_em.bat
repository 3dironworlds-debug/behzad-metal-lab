@echo off
setlocal
cd /d "%~dp0"
if exist ".em_runtime\Scripts\python.exe" goto install
for /f "delims=" %%P in ('where python.exe 2^>nul') do (
  "%%P" -c "import sys,struct; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,14) and struct.calcsize('P')==8 else 1)" >nul 2>&1
  if not errorlevel 1 (
    "%%P" -m venv .em_runtime
    if not errorlevel 1 goto install
  )
)
echo Install a working 64-bit Python 3.10-3.14 and retry.
pause
exit /b 1
:install
".em_runtime\Scripts\python.exe" -m pip install "numpy>=1.26,<3"
if errorlevel 1 (
  echo Numerical engine installation failed. Check internet and Python installation.
  pause
  exit /b 1
)
".em_runtime\Scripts\python.exe" -c "import numpy; print('EM numerical engine ready:', numpy.__version__)"
if errorlevel 1 (pause & exit /b 1)
echo Close the old server and run start.bat again.
pause
