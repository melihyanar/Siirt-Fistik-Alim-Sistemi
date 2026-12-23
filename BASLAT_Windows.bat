@echo off
chcp 65001 >nul
title Siirt Fistik Alim Merkezi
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
echo Site baslatiliyor. Bu pencere acik kaldikca site calisir.
%PY% -m fistik --ornek-veri --tarayici
echo.
echo Sunucu durdu.
pause
