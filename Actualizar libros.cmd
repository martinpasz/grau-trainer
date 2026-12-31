@echo off
cd /d "%~dp0"
if not exist ".runtime\python\python.exe" (
  echo No se encontro Python local. Consulta el README para preparar el entorno.
  pause
  exit /b 1
)
".runtime\python\python.exe" theory.py
pause
