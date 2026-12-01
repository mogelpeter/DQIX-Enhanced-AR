@echo off
rem Double-click: applies the multiplayer fix to the DQIX Enhanced folder this folder is in, then rebuilds the game.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0optimize-multiplayer.ps1" %*
pause
