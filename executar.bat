@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo ERRO: ambiente virtual não encontrado. Execute instalar.bat primeiro.
    exit /b 1
)
echo Abrindo a interface do simulador...
".venv\Scripts\python.exe" -m streamlit run app.py %*
if errorlevel 1 (
    echo ERRO: não foi possível iniciar a interface. Execute instalar.bat e tente novamente.
    exit /b 1
)
exit /b 0
