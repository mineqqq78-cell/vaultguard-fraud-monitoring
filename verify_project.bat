@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [LOI] Chay setup.bat truoc. & exit /b 1)
".venv\Scripts\python.exe" -X utf8 -m scripts.verify_models
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m pytest -q --junitxml=outputs/reports/pytest.xml
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend run build
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend test
if errorlevel 1 exit /b 1
echo [OK] Kiem thu artifact, Python va build frontend deu dat.
