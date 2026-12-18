@echo off
setlocal
cd /d "%~dp0"
if exist ".em_runtime\Scripts\python.exe" (
  ".em_runtime\Scripts\python.exe" -m unittest discover -s tests -p "test_*.py" -v
) else (
  python -m unittest discover -s tests -p "test_*.py" -v
)
pause
