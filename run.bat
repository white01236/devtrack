@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting DevTrack ...
python server.py
pause
