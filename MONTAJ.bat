@echo off
chcp 65001 >nul
cd /d "%~dp0"
title AMERIKA MONTAJ
if not exist ".venv\Scripts\python.exe" (
  echo Avval ORNATISH.bat ni ishga tushiring.
  pause
  exit /b 1
)
rem Papkani shu faylga sudrab tashlasangiz — faqat o'sha loyiha montaj qilinadi.
rem Bo'sh ishga tushirsangiz — 01_YUKLASH dagi barcha yangi loyihalar.
if "%~1"=="" (
  ".venv\Scripts\python.exe" -m amerika avto --format 9:16
) else (
  ".venv\Scripts\python.exe" -m amerika avto "%~1" --format 9:16
)
echo.
echo Tayyor. Variantlar brauzerda ochildi. Yoqqanini tasdiqlang.
pause
