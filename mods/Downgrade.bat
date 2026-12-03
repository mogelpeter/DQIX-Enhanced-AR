@echo off
rem Goes back to a game version the cheats work with (the one in mods\system\game-tested.txt, or the copy the game updater kept in update\previous),
rem puts the cheats in again and builds the game. Use it when the game does not build or run after an update of the game.
rem Your saves, ROM and the cheats stay as they are. Apply.bat offers this by itself when a build fails.
setlocal
cd /d "%~dp0.."
set "NoDefaultCurrentDirectoryInExePath="
set "SYS32=%SystemRoot%\System32"
set "PS=%SYS32%\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS%" set "PS=powershell"
"%SYS32%\tasklist.exe" /fi "imagename eq dqix.exe" 2>nul | "%SYS32%\find.exe" /i "dqix.exe" >nul && ( echo Close the game first, then run this again. & pause & exit /b 3 )
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "mods\system\tools\downgrade.ps1" -Root "%CD%"
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
