@echo off
cd /d "%~dp0"
if not exist ".runtime\python\python.exe" (
  echo No se encontro el entorno local. Consulta el README para instalar Python y Stockfish.
  pause
  exit /b 1
)
start "" "http://127.0.0.1:8000"
".runtime\python\python.exe" app.py
pause
