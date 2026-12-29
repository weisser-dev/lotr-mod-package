@echo off
rem Steam launch option of the game:  "<path to this file>" %command%
rem Shows the Hero Editor first. If the editor fails, the game starts as usual.
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0HeroEditor.ps1" %*
if errorlevel 1 start "" %*
