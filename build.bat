@echo off
cd /d "%~dp0"
echo [1/2] Installing dependencies...
python -m pip install -r requirements.txt pyinstaller
echo [2/2] Building single-file exe...
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin --icon "%~dp0astro.ico" --name "AstroneerTrainer" --distpath "dist" --workpath "build" --specpath "build" astro_gui.py
if exist "dist\AstroneerTrainer.exe" (
  echo [OK] dist\AstroneerTrainer.exe
) else (
  echo [FAIL] build failed, see the log above.
)
pause