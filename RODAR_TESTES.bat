@echo off
cd /d "%~dp0"
python -m unittest testes_modelo -v
pause
