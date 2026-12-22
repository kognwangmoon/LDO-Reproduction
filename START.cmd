@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
set "DISTRO="
if exist "configs\distro.txt" set /p "DISTRO="<"configs\distro.txt"
echo LDO1 / RGCN / CPU
if not defined DISTRO echo WSL: default
if defined DISTRO echo WSL: "%DISTRO%"
echo [1] Test - 8 steps
echo [2] Full training - 10000 steps
echo [3] Watch latest run - progress only
echo [0] Exit
choice /c 1230 /n /m "Select 1, 2, 3 or 0: "
if errorlevel 4 exit /b 0
if errorlevel 3 goto watch
if errorlevel 2 goto full
if not errorlevel 1 exit /b 1
set "MODE=test"
goto run
:watch
set "MODE=watch"
goto run
:full
choice /c YN /n /m "Start 10000 steps from scratch? (Y/N) "
if not "%errorlevel%"=="1" exit /b 0
set "MODE=full"
:run
if not exist "%~dp0scripts\start.sh" goto missing
set "DRIVE="
for %%G in (a b c d e f g h i j k l m n o p q r s t u v w x y z) do if /i "%~d0"=="%%G:" set "DRIVE=%%G"
if not defined DRIVE goto drive_error
set "DIRPATH=%~p0"
set "SCRIPT=/mnt/%DRIVE%%DIRPATH:\=/%scripts/start.sh"
echo Script: "%SCRIPT%"
if defined DISTRO goto custom
wsl.exe --cd / --exec /bin/bash "%SCRIPT%" %MODE%
if not "%errorlevel%"=="0" goto fail
goto done
:custom
wsl.exe --distribution "%DISTRO%" --cd / --exec /bin/bash "%SCRIPT%" %MODE%
if not "%errorlevel%"=="0" goto fail
:done
pause
exit /b 0
:missing
echo Missing "%~dp0scripts\start.sh"
echo Extract the entire project ZIP to a local folder before running START.cmd.
pause
exit /b 1
:drive_error
echo Please extract this project to a local drive such as C: or D:.
pause
exit /b 1
:fail
echo Launch failed. See env\README.md for help.
echo To check the file in Ubuntu, run:
echo ls -l "%SCRIPT%"
pause
exit /b 1
