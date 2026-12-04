@echo off
setlocal
set "PYTHONPATH=%~dp0src"
py -3.12 -B -m gym_listening.main --gui --root "%~dp0." %*
if errorlevel 1 pause
