@echo off
setlocal
cd /d "%~dp0"
echo === KokoroTTS setup ===
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys,struct; assert (3,10) <= sys.version_info[:2] <= (3,12) and struct.calcsize('P') == 8" >nul 2>&1
  if not errorlevel 1 goto existing
  echo Existing .venv is incompatible or broken. Rename it to .venv_backup and try again.
  goto failed
)
for %%V in (3.12 3.11 3.10) do (
  py -%%V -c "import struct; assert struct.calcsize('P') == 8" >nul 2>&1
  if not errorlevel 1 (
    py -%%V setup_kokoro.py
    if errorlevel 1 goto failed
    goto success
  )
)
python -c "import sys,struct; assert (3,10) <= sys.version_info[:2] <= (3,12) and struct.calcsize('P') == 8" >nul 2>&1
if errorlevel 1 goto missing
python setup_kokoro.py
if errorlevel 1 goto failed
goto success
:existing
".venv\Scripts\python.exe" setup_kokoro.py
if errorlevel 1 goto failed
goto success
:missing
echo Install Python 3.12 64-bit from https://www.python.org/downloads/windows/
echo In the installer, enable Python Launcher, Tcl/Tk and Add python.exe to PATH.
echo Then close this window and double-click setup.bat again.
goto failed
:success
echo.
echo SETUP OK. Double-click run.bat to open the application.
pause
exit /b 0
:failed
echo.
echo SETUP FAILED. Read the error above. If available, send logs\setup.log for help.
pause
exit /b 1
