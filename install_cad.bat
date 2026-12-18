@echo off
setlocal
cd /d "%~dp0"
if exist ".cad_runtime\Scripts\python.exe" goto install
for /f "delims=" %%P in ('where python.exe 2^>nul') do (
  "%%P" -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
  if not errorlevel 1 (
    "%%P" -m venv .cad_runtime
    if not errorlevel 1 goto install
  )
)
echo Install Python 3.10-3.13 (64-bit) and retry.
pause
exit /b 1
:install
".cad_runtime\Scripts\python.exe" -m pip install "cadquery>=2.6,<3"
if errorlevel 1 (
  echo CAD installation failed. Check internet and Python version.
  pause
  exit /b 1
)
".cad_runtime\Scripts\python.exe" -c "import cadquery; print('CAD engine ready:', cadquery.__version__)"
pause
