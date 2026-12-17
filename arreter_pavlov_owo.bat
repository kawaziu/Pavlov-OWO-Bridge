@echo off
title Pavlov OWO Bridge - arret
echo Arret du pont et du programme OWO...
taskkill /F /T /FI "WINDOWTITLE eq OWO Pont*" >nul 2>nul
taskkill /F /T /FI "WINDOWTITLE eq Pont bHaptics*" >nul 2>nul
echo.
echo Termine. Vous pouvez aussi fermer MyOWO et bHaptics Player si vous ne les utilisez plus.
echo.
pause
