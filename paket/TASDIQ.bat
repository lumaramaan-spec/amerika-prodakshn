@echo off
chcp 65001 >nul
cd /d "%~dp0"
set /p L=Loyiha nomi (papka nomi): 
set /p N=Qaysi variant raqami (1,2,3...): 
AMERIKA_MONTAJ.exe tasdiq "%L%" %N%
pause
