@echo off
chcp 65001 >nul
set "KODI=F:\空之境界_BDMV主机版\_tools\kodi\app\kodi.exe"
set "DISC="
for %%D in (H I) do (
  if exist "%%D:\BDMV\index.bdmv" (
    if not defined DISC set "DISC=%%D"
  )
)
if not defined DISC (
  echo 请先只读挂载 KNK_BD1_MOVIE.iso 或 KNK_BD2_MOVIE.iso
  pause
  exit /b 1
)
start "" "%KODI%" "bluray://%DISC%%%3A/"
