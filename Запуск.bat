@echo off
cd /d "%~dp0"
py -3.12 matchdesk.py
if errorlevel 1 pause