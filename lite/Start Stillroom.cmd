@echo off
setlocal
cd /d "%~dp0" || goto failed
echo Stillroom Lite - first prototype for Windows x64
echo Keep this window open. Press Ctrl+C here to stop the reader.
if not exist "support\python\python.exe" goto failed
"support\python\python.exe" -B "support\setup_lite.py"
if errorlevel 1 goto failed
"support\python\python.exe" -B "support\server.py"
if errorlevel 1 goto failed
exit /b 0
:failed
echo Please extract the entire ZIP into a writable folder and see READ ME FIRST.txt.
pause
exit /b 1
