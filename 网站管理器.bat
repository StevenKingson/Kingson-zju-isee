@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import yaml, mkdocs, mutagen, PIL.ImageTk" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r scripts\manager-requirements.txt
  if errorlevel 1 goto failed
)
if not exist ".venv\Scripts\pythonw.exe" goto failed
start "" ".venv\Scripts\pythonw.exe" "scripts\site_manager.py"
exit /b
:failed
echo 网站的 Python 环境未能准备好。请参照网站操作指南。
pause
exit /b 1
