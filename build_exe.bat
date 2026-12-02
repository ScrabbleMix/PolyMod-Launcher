@echo off
rem Builds "PolyMod Launcher.exe" into the dist folder. Keep this file in the folder with fnf_launcher.py and assets.
cd /d "%~dp0"

if not exist "fnf_launcher.py" goto no_script
if not exist "assets\" goto no_assets

set "ICON_FILE="
if exist "PolyMod_Launcher.ico" set "ICON_FILE=PolyMod_Launcher.ico"
if not defined ICON_FILE if exist "launcher.ico" set "ICON_FILE=launcher.ico"
set "ICON_ARG="
if defined ICON_FILE set "ICON_ARG=--icon %ICON_FILE%"
if defined ICON_FILE echo Icon: %ICON_FILE%
if not defined ICON_FILE echo No icon file in this folder: the default icon is used.

echo.
echo Installing the build tools: PyInstaller, pygame-ce, Pillow...
py -m pip install --upgrade pyinstaller pygame-ce pillow
if errorlevel 1 goto failed

echo.
echo Building PolyMod Launcher.exe, this takes a few minutes...
py -m PyInstaller --noconfirm --clean --onefile --windowed --name "PolyMod Launcher" %ICON_ARG% --add-data "assets;assets" --collect-all pygame fnf_launcher.py
if errorlevel 1 goto failed

echo.
echo Ready: dist\PolyMod Launcher.exe
goto end

:no_script
echo fnf_launcher.py is not in this folder. Put build_exe.bat next to it.
goto end

:no_assets
echo The assets folder is not in this folder. Put build_exe.bat next to it.
goto end

:failed
echo The build failed. Read the messages above.

:end
echo.
pause
