@echo off
chcp 65001 >nul
cd /d "%~dp0fistik_sunucu"
echo Bu islem sitedeki butun kayitlari siler ve ornek verilere doner.
echo Once siteyi calistiran siyah pencereyi kapatin.
set /p CEVAP=Devam etmek icin E yazip Enter'a basin: 
if /i not "%CEVAP%"=="E" exit /b
if exist fistik.db del /q fistik.db
if exist odeme_talimatlari.csv del /q odeme_talimatlari.csv
echo Sifirlandi. BASLAT_Windows.bat ile yeniden baslatin.
pause
