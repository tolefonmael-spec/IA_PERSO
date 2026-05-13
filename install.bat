@echo off
:: ══════════════════════════════════════════════════
:: JARVIS - Script d'installation automatique Windows
:: ══════════════════════════════════════════════════

echo.
echo  ╔══════════════════════════════════════╗
echo  ║     JARVIS - Installation             ║
echo  ╚══════════════════════════════════════╝
echo.

:: Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installé ou pas dans le PATH.
    echo Téléchargez Python 3.10+ sur https://python.org
    pause
    exit /b 1
)

echo [OK] Python détecté.
python --version

echo.
echo [1/4] Mise à jour de pip...
python -m pip install --upgrade pip

echo.
echo [2/4] Installation des dépendances principales...
pip install PySide6 pyttsx3 SpeechRecognition Pillow anthropic

echo.
echo [3/4] Installation de PyAudio (micro)...
:: PyAudio peut nécessiter des étapes supplémentaires
pip install pyaudio
if errorlevel 1 (
    echo [AVERTISSEMENT] PyAudio n'a pas pu s'installer automatiquement.
    echo Tentative avec pipwin...
    pip install pipwin
    pipwin install pyaudio
    if errorlevel 1 (
        echo.
        echo [INFO] Installez PyAudio manuellement :
        echo   1. Téléchargez le wheel sur : https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
        echo   2. pip install PyAudio-0.2.14-cp311-cp311-win_amd64.whl
        echo   La reconnaissance vocale sera désactivée sans PyAudio.
        echo.
    )
)

echo.
echo [4/4] Création des dossiers nécessaires...
if not exist "logs" mkdir logs
if not exist "assets" mkdir assets

echo.
echo ══════════════════════════════════════
echo  Installation terminée !
echo ══════════════════════════════════════
echo.
echo Pour lancer JARVIS :
echo   python main.py
echo.
echo Pour activer l'IA fallback (optionnel) :
echo   set ANTHROPIC_API_KEY=votre_cle_api
echo   python main.py
echo.
pause
