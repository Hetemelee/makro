@echo off
title Piramit Makro Yoneticisi
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo Bir hata olustu veya bagimliliklar eksik.
    echo Bagimliliklari yuklemek icin: pip install -r requirements.txt
    pause
)
