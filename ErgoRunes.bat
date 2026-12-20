@echo off
rem ErgoRunes : appli residente (icone de la zone de notification, Ctrl+Alt+D).
cd /d "%~dp0"
start "" "%~dp0.venv\Scripts\pythonw.exe" -m ergorunes
