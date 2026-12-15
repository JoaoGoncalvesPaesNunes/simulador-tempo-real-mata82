@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
echo Instalando o Simulador de Sistemas em Tempo Real...
set "STR_PYTHON="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>&1
if not errorlevel 1 set "STR_PYTHON=py -3"
if defined STR_PYTHON goto python_ok
python -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>&1
if not errorlevel 1 set "STR_PYTHON=python"
if not defined STR_PYTHON (
    echo ERRO: Python 3.11 ou superior não foi encontrado.
    echo Instale o Python e habilite a opção de adicioná-lo ao PATH.
    exit /b 1
)
:python_ok
if exist ".venv\Scripts\python.exe" goto install_packages
echo Criando o ambiente virtual .venv...
%STR_PYTHON% -m venv .venv
if errorlevel 1 (
    echo ERRO: não foi possível criar o ambiente virtual.
    exit /b 1
)
:install_packages
echo Instalando as dependências...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERRO: falha ao instalar dependências. Verifique a conexão e tente novamente.
    exit /b 1
)
echo Instalação concluída. Execute executar.bat para abrir a interface.
echo Para testar: .venv\Scripts\python.exe -m pytest -v
exit /b 0
