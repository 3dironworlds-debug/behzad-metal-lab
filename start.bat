@echo off
setlocal
cd /d "%~dp0"
set "SCRIPT=%~dp0launcher.py"
if not exist "%SCRIPT%" (
  echo ERROR: launcher.py was not found beside start.bat.
  pause
  exit /b 1
)

rem An explicit interpreter path can be supplied as the first argument.
if not "%~1"=="" (
  "%~1" -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
  if errorlevel 1 goto no_python
  "%~1" "%SCRIPT%"
  goto done
)

rem Prefer the isolated numerical runtime if installed; fall back if broken.
if exist "%~dp0.em_runtime\Scripts\python.exe" (
  "%~dp0.em_runtime\Scripts\python.exe" -c "import numpy" >nul 2>&1
  if not errorlevel 1 (
    "%~dp0.em_runtime\Scripts\python.exe" "%SCRIPT%"
    goto done
  )
)

rem Try every interpreter found on PATH. Do not use the Windows py launcher,
rem which can retain a stale virtual-environment path on some installations.
for /f "usebackq delims=" %%P in (`where python.exe 2^>nul`) do (
  "%%P" -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
  if not errorlevel 1 (
    "%%P" "%SCRIPT%"
    goto done
  )
)
for /f "usebackq delims=" %%P in (`where python3.exe 2^>nul`) do (
  "%%P" -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
  if not errorlevel 1 (
    "%%P" "%SCRIPT%"
    goto done
  )
)

:no_python
echo ERROR: No working Python 3.9+ interpreter was found.
echo Install Python 3.9 or newer, then run start.bat again.
echo Or pass the full path to python.exe, for example:
echo start.bat "C:\Python313\python.exe"
echo This launcher does not change PATH, registry, or Windows settings.
set "RESULT=1"
goto finish

:done
set "RESULT=%ERRORLEVEL%"
:finish
if not "%RESULT%"=="0" pause
exit /b %RESULT%
