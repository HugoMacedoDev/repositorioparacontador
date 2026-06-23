@echo off
chcp 65001 > nul
:menu
cls
echo =======================================================
echo          PORTAL SIGA - MENU DE EXTRAÇÃO
echo =======================================================
echo.
echo  [1] Extrair Cadastro de Empresas (cadastro_empresas.csv)
echo  [2] Extrair NFC-e das Empresas (resumo_nfce.csv)
echo  [3] Sair
echo.
echo =======================================================
set /p opcao="Escolha uma opção (1-3): "

if "%opcao%"=="1" goto opcao1
if "%opcao%"=="2" goto opcao2
if "%opcao%"=="3" goto sair
goto menu

:opcao1
cls
echo =======================================================
echo     INICIANDO EXTRAÇÃO DO CADASTRO DE EMPRESAS
echo =======================================================
echo.
.venv\Scripts\python.exe workers\extrairEmpresas.py
echo.
echo Pressione qualquer tecla para voltar ao menu...
pause > nul
goto menu

:opcao2
cls
echo =======================================================
echo     INICIANDO EXTRAÇÃO DE NFC-e DAS EMPRESAS
echo =======================================================
echo.
.venv\Scripts\python.exe workers\extrairNfce.py
echo.
echo Pressione qualquer tecla para voltar ao menu...
pause > nul
goto menu

:sair
exit
