@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (echo [LOI] Can Node.js LTS. & exit /b 1)
if exist ".venv\Scripts\python.exe" goto install
if exist ".python\cpython-3.12.15-windows-x86_64-none\python.exe" (
  ".python\cpython-3.12.15-windows-x86_64-none\python.exe" -m venv .venv
) else (
  py -3.12 -m venv .venv
)
if errorlevel 1 (echo [LOI] Cai Python 3.12 va Python Launcher truoc. & exit /b 1)
:install
".venv\Scripts\python.exe" -X utf8 -m ensurepip --upgrade
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m pip install -r requirements-lock.txt
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend ci --no-audit --no-fund
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m scripts.init_local
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m scripts.download_dataset
if errorlevel 1 exit /b 1
if not exist main.ipynb ".venv\Scripts\python.exe" -X utf8 -m scripts.build_notebook
".venv\Scripts\python.exe" -X utf8 -m nbconvert --to notebook --execute main.ipynb --inplace --ExecutePreprocessor.timeout=3600
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m alembic upgrade head
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -X utf8 -m scripts.seed_demo
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend run build
if errorlevel 1 exit /b 1
echo [OK] Khoi tao thanh cong. Chay run_all.bat. Tai khoan: .runtime/local-account.txt
