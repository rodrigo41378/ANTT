@echo off
cd /d "%~dp0"
python simulador_logistico_tkinter.py
if errorlevel 1 pause
