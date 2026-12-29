@echo off
setlocal
cd /d "%~dp0"
ver > boot.txt
echo %PROCESSOR_ARCHITECTURE% >> boot.txt
reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion" /v EditionID >> boot.txt 2>&1
reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion" /v BuildLabEx >> boot.txt 2>&1
coverage.exe samples.tsv proof.bin > run.tsv 2> engine.txt
echo coverage %errorlevel% >> boot.txt
advances.exe old-Sora[wght].ttf Sora[wght].ttf > regular.tsv 2> regular.txt
echo regular %errorlevel% >> boot.txt
advances.exe old-Sora-Italic[wght].ttf Sora-Italic[wght].ttf > italic.tsv 2> italic.txt
echo italic %errorlevel% >> boot.txt
type boot.txt
findstr /b /c:"coverage 0" boot.txt >nul || exit /b 1
findstr /b /c:"regular 0" boot.txt >nul || exit /b 1
findstr /b /c:"italic 0" boot.txt >nul || exit /b 1
