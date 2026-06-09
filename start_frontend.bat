@echo off
title World Cup xG — Frontend
echo.
echo  ======================================
echo   World Cup xG — Streamlit Frontend
echo   http://localhost:8501
echo  ======================================
echo.
cd /d %~dp0frontend

echo Installing frontend dependencies...
C:\Users\subas\AppData\Local\Programs\Python\Python311\python.exe -m pip install -r requirements.txt -q

echo.
echo Starting Streamlit app on http://localhost:8501 ...
C:\Users\subas\AppData\Local\Programs\Python\Python311\python.exe -m streamlit run app.py --server.port 8501
pause
