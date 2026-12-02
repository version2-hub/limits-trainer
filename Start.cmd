@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0" || exit /b 1

set "TRAINER_PYTHON=.venv\Scripts\python.exe"
if not exist "%TRAINER_PYTHON%" goto build_environment
"%TRAINER_PYTHON%" -c "import sys; raise SystemExit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if not errorlevel 1 goto check_packages

:build_environment
echo Подготавливаем окружение Python 3.12...
for /d %%P in (.python\cpython-3.12-*) do (
    if exist "%%~fP\python.exe" (
        "%%~fP\python.exe" -m venv .venv
        if not errorlevel 1 goto check_packages
    )
)

where py.exe >nul 2>&1
if errorlevel 1 goto find_python
py -3.12 -m venv .venv
if not errorlevel 1 goto check_packages

:find_python
for /f "delims=" %%P in ('where python.exe 2^>nul') do (
    if /i not "%%~dpP"=="%LOCALAPPDATA%\Microsoft\WindowsApps\" (
        "%%P" -c "import sys; raise SystemExit(sys.version_info[:2] != (3, 12))" >nul 2>&1
        if not errorlevel 1 (
            "%%P" -m venv .venv
            if not errorlevel 1 goto check_packages
        )
    )
)
goto python_error

:check_packages
"%TRAINER_PYTHON%" -c "import streamlit, sympy, requests, pytest" >nul 2>&1
if not errorlevel 1 goto start
"%TRAINER_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto failed

:start
"%TRAINER_PYTHON%" -m streamlit run app.py
if errorlevel 1 goto failed
popd
exit /b 0

:python_error
echo Для первого запуска установите Python 3.12 и запустите Start.cmd снова.
:failed
echo Запуск не завершился. Причина указана выше.
pause
popd
exit /b 1
