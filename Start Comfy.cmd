@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" comfy_server.py
if errorlevel 1 pause
