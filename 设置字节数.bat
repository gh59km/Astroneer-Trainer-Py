@echo off
cd /d "%~dp0"
set /p v=Bytes value (Enter = 999999): 
if "%v%"=="" set v=999999
python astro_tool.py set %v%
pause
