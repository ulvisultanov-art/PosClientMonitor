@echo off
title PosClientMonitor - POS Server
cd /d "%~dp0"
if exist "%~dp0chrome_data\Default\Preferences" del /q "%~dp0chrome_data\Default\Preferences" >nul 2>&1
python pos_server.py --chrome --port=7700
