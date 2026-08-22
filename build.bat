@echo off
setlocal enabledelayedexpansion

echo ============================================
echo  Tkinter GUI Builder - Windows Build Script
echo ============================================

python --version >nul 2>&1
if errorlevel 1 (
  echo Python is required. Install Python 3.10+ and try again.
  exit /b 1
)

echo Installing build dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo Building executable with PyInstaller...
pyinstaller --noconfirm --clean gui_builder.spec
if errorlevel 1 (
  echo PyInstaller build failed.
  exit /b 1
)

where makensis >nul 2>&1
if errorlevel 1 (
  echo NSIS ^(makensis^) was not found. Install NSIS from https://nsis.sourceforge.io/
  echo The standalone executable is available in dist\TkinterGuiBuilder.exe
  exit /b 0
)

echo Building NSIS installer...
makensis installer.nsi
if errorlevel 1 (
  echo NSIS build failed.
  exit /b 1
)

echo.
echo Build complete:
echo   dist\TkinterGuiBuilder.exe
echo   dist\TkinterGuiBuilder-Setup.exe
endlocal
