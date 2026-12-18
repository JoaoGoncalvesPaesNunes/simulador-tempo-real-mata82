@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 (
        echo Instale o Python 3.11 ou superior e tente novamente.
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import streamlit, plotly" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)

".venv\Scripts\python.exe" -m streamlit run app.py --browser.gatherUsageStats=false --client.toolbarMode=minimal %*
exit /b %errorlevel%
