@echo off
title Buzon de Preguntas
cd /d "%~dp0"
rem first run (or a failed install): create the venv and install the dependencies
"venv\Scripts\python.exe" -c "import watchdog" 2>nul || (
    echo Primera vez: instalando lo necesario, tarda 1-2 minutos...
    py -3 -m venv venv 2>nul || python -m venv venv || goto :error
    "venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
)
"venv\Scripts\python.exe" bot.py
rem keep the window open if the bot stops, so the error stays visible
pause
exit /b

:error
echo.
echo [ERROR] No se pudo instalar. Revisa que Python este instalado con "Add python.exe to PATH" (paso 1 del README).
pause
