@echo off
chcp 65001 >nul
cd /d "%~dp0frontend"
where node >nul 2>nul
if errorlevel 1 (echo [LOI] Can cai Node.js LTS. & exit /b 1)
if not exist "node_modules\vite\bin\vite.js" (echo [LOI] Chay setup.bat truoc. & exit /b 1)
call npm.cmd run dev
