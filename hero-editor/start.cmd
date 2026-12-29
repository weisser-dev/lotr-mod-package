@echo off
rem Steam launch option of the game:  "<path to this file>" %command%
rem Shows the Hero Editor first. If the editor fails, the game starts as usual.
del "%~dp0menu.up" 2>nul
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0HeroEditor.ps1" %*
if errorlevel 1 if not exist "%~dp0menu.up" start "" %*
