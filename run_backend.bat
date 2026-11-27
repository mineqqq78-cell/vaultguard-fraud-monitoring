@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [LOI] Chay setup.bat truoc. & exit /b 1)
if not exist ".env" (echo [LOI] Thieu .env. Chay setup.bat truoc. & exit /b 1)
".venv\Scripts\python.exe" -X utf8 -m alembic upgrade head
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
