@echo off
title World Cup xG — Backend API
echo.
echo  ======================================
echo   World Cup xG — FastAPI Backend
echo   http://localhost:8000/docs
echo  ======================================
echo.
cd /d %~dp0backend

echo Installing backend dependencies...
C:\Users\subas\AppData\Local\Programs\Python\Python311\python.exe -m pip install -r requirements.txt -q

echo.
echo Starting FastAPI server on http://localhost:8000 ...
C:\Users\subas\AppData\Local\Programs\Python\Python311\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
pause
