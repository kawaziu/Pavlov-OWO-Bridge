@echo off
rem ==========================================================
rem =  PAVLOV OWO BRIDGE                                     =
rem =  Pont communautaire Pavlov VR et veste OWO Skin        =
rem =                                                        =
rem =  Developpe par kawaziu                                 =
rem =  github.com/kawaziu/Pavlov-OWO-Bridge                  =
rem ==========================================================
setlocal
title Pavlov OWO Bridge - lanceur

rem ===== REGLAGES =====================================================
rem (L'intensite generale se regle dans owo-pont\effets.json : reglages, gain)
rem 1 = lancer aussi Pavlov via Steam, 0 = je le lance moi-meme
set LANCER_PAVLOV=1
rem ====================================================================

cd /d "%~dp0"

echo === Pavlov OWO Bridge ===
echo.

rem --- Verifications ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python est introuvable. Reinstallez-le en cochant Add Python to PATH.
    pause
    exit /b 1
)
where dotnet >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] .NET est introuvable. Installez le SDK .NET 8.
    pause
    exit /b 1
)
if not exist "pont_bhaptics.py" (
    echo [ERREUR] pont_bhaptics.py est introuvable dans ce dossier.
    pause
    exit /b 1
)
if not exist "owo-pont\Program.cs" (
    echo [ERREUR] Le dossier owo-pont est introuvable a cote de ce fichier.
    pause
    exit /b 1
)

rem --- Mise a jour depuis GitHub (propose, jamais automatique) ---
if exist "mise_a_jour.py" (
    python mise_a_jour.py
    if errorlevel 2 (
        echo.
        echo Mise a jour installee. Fermez cette fenetre et relancez le lanceur.
        pause
        exit /b 0
    )
)

rem --- Modules Python necessaires : installes automatiquement s'ils manquent ---
python -c "import websockets, cryptography" >nul 2>nul
if errorlevel 1 (
    echo Installation des modules Python necessaires, un instant...
    if exist "requirements.txt" (
        python -m pip install --disable-pip-version-check -r requirements.txt
    ) else (
        python -m pip install --disable-pip-version-check websockets cryptography
    )
    if errorlevel 1 (
        echo [ERREUR] L'installation a echoue. Verifiez votre connexion internet.
        pause
        exit /b 1
    )
    echo [OK] Modules installes.
)

rem --- 1. bHaptics Player doit tourner ---
:verif_player
tasklist /FI "IMAGENAME eq BhapticsPlayer.exe" 2>nul | find /I "BhapticsPlayer.exe" >nul
if errorlevel 1 (
    echo bHaptics Player n'est pas lance.
    echo Lancez-le, puis appuyez sur une touche pour continuer.
    pause >nul
    goto verif_player
)
echo [OK] bHaptics Player est lance.

rem --- 2. MyOWO : impossible a verifier automatiquement ---
echo.
echo Verifiez que MyOWO est ouvert et que la veste est connectee et calibree.
echo Appuyez sur une touche pour continuer.
pause >nul

rem --- 3. Programme OWO (C#) ---
echo.
echo [1/3] Demarrage du programme OWO...
start "OWO Pont" /D "%~dp0owo-pont" cmd /k dotnet run
echo       Attente de la connexion a la veste...
timeout /t 12 /nobreak >nul

rem --- 4. Pont Python ---
echo [2/3] Demarrage du pont...
start "Pont bHaptics" /D "%~dp0" cmd /k python pont_bhaptics.py
timeout /t 4 /nobreak >nul

rem --- 5. Pavlov ---
if "%LANCER_PAVLOV%"=="1" (
    echo [3/3] Lancement de Pavlov via Steam...
    start "" "steam://rungameid/555160"
) else (
    echo [3/3] Lancez Pavlov maintenant.
)

echo.
echo Tout est lance. Dans les deux fenetres noires, vous devez voir :
echo   - OWO Pont     : "Pret. Ecoute sur 127.0.0.1:9876"
echo   - Pont bHaptics: "Pont pret" puis "Jeu connecte" quand Pavlov demarre
echo.
echo POUR ARRETER : fermez Pavlov, puis lancez arreter_pavlov_owo.bat
echo.
pause