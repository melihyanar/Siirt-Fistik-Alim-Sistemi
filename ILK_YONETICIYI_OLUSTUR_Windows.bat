@echo off
chcp 65001 >nul
title Ilk yonetici hesabi
cd /d "%~dp0fistik_sunucu"
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo  Python 3.9 veya ustu bulunamadi.
  echo  1^) https://www.python.org/downloads/ adresinden Python'u indirip kurun.
  echo  2^) Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretleyin.
  echo  3^) Bu dosyaya yeniden cift tiklayin.
  echo.
  pause
  exit /b 1
)
set PYTHONIOENCODING=utf-8
echo Gercek kullanim icin ilk yonetici hesabini olusturur (ornek veriler OLMADAN).
echo Parola yazilirken ekranda gorunmez; yazip Enter'a basin.
echo.
%PY% -m fistik --ilk-yonetici
echo.
echo Sonra siteyi ornek verisiz baslatmak icin bu klasorde:  %PY% -m fistik --tarayici
pause
