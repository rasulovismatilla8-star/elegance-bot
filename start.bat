@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Установка зависимостей...
python -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo Не удалось установить зависимости. Проверьте, что установлен Python: https://www.python.org/downloads/
    pause
    exit /b 1
)
python main.py
pause
