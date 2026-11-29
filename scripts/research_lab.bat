@echo off
cd /d "%~dp0.."
py -3.11 engine\research_gui.py
if errorlevel 1 pause
