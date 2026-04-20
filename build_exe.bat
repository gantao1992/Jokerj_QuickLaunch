@echo off
cd /d "%~dp0"

echo [1/3] Installing runtime dependencies...
python -m pip install -q -r requirements.txt

echo [2/3] Installing PyInstaller...
python -m pip install -q -r requirements-build.txt

echo [3/3] Building single-file exe (no console)...
python -m PyInstaller --noconfirm --clean ^
  --onefile ^
  --windowed ^
  --name QuickLaunch ^
  --hidden-import PyQt5.sip ^
  main.py

if errorlevel 1 (
  echo Build failed. Check Python and pip install.
  pause
  exit /b 1
)

echo.
echo Done: dist\QuickLaunch.exe
echo You can rename it to Chinese name if you like.
echo grid_bindings.json will be created next to the exe when you run it.
pause
