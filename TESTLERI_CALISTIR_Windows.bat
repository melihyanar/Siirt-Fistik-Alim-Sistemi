@echo off
chcp 65001 >nul
title Fistik projesi testleri
cd /d "%~dp0"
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
echo pytest kuruluyor (ilk seferde internet gerekir)...
%PY% -m pip install --quiet --disable-pip-version-check pytest
echo.
echo === 1. Birim testleri ve gercek sunucuya karsi kabul testleri ===
%PY% hepsini_test_et.py
echo.
echo === 2. Hatali surum denemesi (36 bozuk surum, birkac dakika surer) ===
cd /d "%~dp0dogrulama_paketi"
%PY% mutasyon.py
echo.
pause
