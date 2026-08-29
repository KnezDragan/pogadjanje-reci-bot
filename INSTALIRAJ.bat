@echo off
title Instalacija - Pogadjanje Reci Bot
cd /d "%~dp0"
echo Instaliram potrebne Python pakete...
python -m pip install -r requirements.txt
echo.
echo Instalacija zavrsena.
pause
