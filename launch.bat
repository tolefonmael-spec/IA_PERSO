@echo off
:: Lance JARVIS sans fenêtre console
:: Double-cliquez sur ce fichier pour démarrer JARVIS

cd /d "%~dp0"

:: Optionnel : charger la clé API depuis un fichier .env
if exist ".env" (
    for /f "delims== tokens=1,2" %%a in (.env) do (
        set %%a=%%b
    )
)

:: Lancer sans console visible
pythonw main.py

:: Si pythonw n'existe pas, utiliser python normalement
if errorlevel 1 (
    python main.py
)
