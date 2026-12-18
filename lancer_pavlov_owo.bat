@echo off
rem ==========================================================
rem =  PAVLOV OWO BRIDGE                                     =
rem =  Community bridge: Pavlov VR and OWO Skin vest         =
rem =  Pont communautaire Pavlov VR et veste OWO Skin        =
rem =                                                        =
rem =  Developed by / Developpe par kawaziu                  =
rem =  github.com/kawaziu/Pavlov-OWO-Bridge                  =
rem ==========================================================
setlocal
title Pavlov OWO Bridge - launcher / lanceur

rem ===== SETTINGS / REGLAGES ==========================================
rem [EN] Overall intensity is set in owo-pont\effets.json (reglages, gain)
rem [FR] L'intensite generale se regle dans owo-pont\effets.json (reglages, gain)
rem [EN] 1 = also start Pavlov through Steam, 0 = I start it myself
rem [FR] 1 = lancer aussi Pavlov via Steam, 0 = je le lance moi-meme
set LANCER_PAVLOV=1
rem ====================================================================

cd /d "%~dp0"

echo === Pavlov OWO Bridge ===
echo.

rem --- [EN] Checks / [FR] Verifications ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Reinstall it and tick Add Python to PATH.
    echo [ERREUR] Python est introuvable. Reinstallez-le en cochant Add Python to PATH.
    pause
    exit /b 1
)
where dotnet >nul 2>nul
if errorlevel 1 (
    echo [ERROR] .NET not found. Install the .NET 8 SDK.
    echo [ERREUR] .NET est introuvable. Installez le SDK .NET 8.
    pause
    exit /b 1
)
if not exist "pont_bhaptics.py" (
    echo [ERROR] pont_bhaptics.py not found in this folder.
    echo [ERREUR] pont_bhaptics.py est introuvable dans ce dossier.
    pause
    exit /b 1
)
if not exist "owo-pont\Program.cs" (
    echo [ERROR] The owo-pont folder is missing next to this file.
    echo [ERREUR] Le dossier owo-pont est introuvable a cote de ce fichier.
    pause
    exit /b 1
)

rem --- [EN] Update from GitHub: offered, never automatic ---
rem --- [FR] Mise a jour depuis GitHub : proposee, jamais automatique ---
if exist "mise_a_jour.py" (
    python mise_a_jour.py
    if errorlevel 2 (
        echo.
        echo Update installed. Close this window and start the launcher again.
        echo Mise a jour installee. Fermez cette fenetre et relancez le lanceur.
        pause
        exit /b 0
    )
)

rem --- [EN] Python modules: installed automatically if missing ---
rem --- [FR] Modules Python : installes automatiquement s'ils manquent ---
python -c "import websockets, cryptography" >nul 2>nul
if errorlevel 1 (
    echo Installing the required Python modules, one moment...
    echo Installation des modules Python necessaires, un instant...
    if exist "requirements.txt" (
        python -m pip install --disable-pip-version-check -r requirements.txt
    ) else (
        python -m pip install --disable-pip-version-check websockets cryptography
    )
    if errorlevel 1 (
        echo [ERROR] Installation failed. Check your internet connection.
        echo [ERREUR] L'installation a echoue. Verifiez votre connexion internet.
        pause
        exit /b 1
    )
    echo [OK] Modules installed / Modules installes.
)

rem --- [EN] 1. bHaptics Player must be running ---
rem --- [FR] 1. bHaptics Player doit tourner ---
:verif_player
tasklist /FI "IMAGENAME eq BhapticsPlayer.exe" 2>nul | find /I "BhapticsPlayer.exe" >nul
if errorlevel 1 (
    echo bHaptics Player is not running. Start it, then press any key to continue.
    echo bHaptics Player n'est pas lance. Lancez-le, puis appuyez sur une touche pour continuer.
    pause >nul
    goto verif_player
)
echo [OK] bHaptics Player is running / est lance.

rem --- [EN] 2. MyOWO: cannot be checked automatically ---
rem --- [FR] 2. MyOWO : impossible a verifier automatiquement ---
echo.
echo Check that MyOWO is open and the vest is connected and calibrated.
echo Verifiez que MyOWO est ouvert et que la veste est connectee et calibree.
echo Press any key to continue / Appuyez sur une touche pour continuer.
pause >nul

rem --- [EN] 3. OWO program (C#) / [FR] 3. Programme OWO (C#) ---
echo.
echo [1/3] Starting the OWO program / Demarrage du programme OWO...
start "OWO Pont" /D "%~dp0owo-pont" cmd /k dotnet run
echo       Waiting for the vest connection / Attente de la connexion a la veste...
timeout /t 12 /nobreak >nul

rem --- [EN] 4. Python bridge / [FR] 4. Pont Python ---
echo [2/3] Starting the bridge / Demarrage du pont...
start "Pont bHaptics" /D "%~dp0" cmd /k python pont_bhaptics.py
timeout /t 4 /nobreak >nul

rem --- [EN] 5. Pavlov / [FR] 5. Pavlov ---
if "%LANCER_PAVLOV%"=="1" (
    echo [3/3] Starting Pavlov through Steam / Lancement de Pavlov via Steam...
    start "" "steam://rungameid/555160"
) else (
    echo [3/3] Start Pavlov now / Lancez Pavlov maintenant.
)

echo.
echo Everything is started. In the two black windows you should see:
echo Tout est lance. Dans les deux fenetres noires, vous devez voir :
echo   - OWO Pont      : "Ready / Pret. Listening / Ecoute sur 127.0.0.1:9876"
echo   - Pont bHaptics : "Bridge ready / Pont pret" then "Game connected / Jeu connecte"
echo.
echo TO STOP: close Pavlov, then run arreter_pavlov_owo.bat
echo POUR ARRETER : fermez Pavlov, puis lancez arreter_pavlov_owo.bat
echo.
pause