@echo off
setlocal
set "PS1=%~dp0launch.ps1"
if not exist "%PS1%" (
  echo [ERROR] launch.ps1 not found next to this file.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
if errorlevel 1 (
  echo.
  pause
)
endlocal