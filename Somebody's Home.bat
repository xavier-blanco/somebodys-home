@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 app\app.py && exit /b 0)
where python >nul 2>nul && (python app\app.py && exit /b 0)
echo You need Python (free). Install it from https://www.python.org/downloads/ and open this again.
echo Falta Python (gratuito). Instalalo desde https://www.python.org/downloads/ y vuelve a abrir esto.
pause
