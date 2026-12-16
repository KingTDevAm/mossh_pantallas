@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py mossh_local.py) else (python mossh_local.py)
pause
