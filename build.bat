@echo off
REM Rebuilds ChilloutPlaytestTracker.exe into the "dist" folder.
REM Needs Python with: pip install pyinstaller pillow pystray
cd /d "%~dp0src"
python make_icon.py || goto :err
pyinstaller --noconfirm --onefile --noconsole --name ChilloutPlaytestTracker ^
  --icon "%~dp0src\icon.ico" --add-data "%~dp0src\index.html;." --add-data "%~dp0src\icon.ico;." ^
  --hidden-import pystray._win32 ^
  --distpath "%~dp0dist" --workpath "%~dp0build" --specpath "%~dp0build" ^
  server.py || goto :err
echo.
echo Built: %~dp0dist\ChilloutPlaytestTracker.exe
exit /b 0
:err
echo Build failed.
exit /b 1
