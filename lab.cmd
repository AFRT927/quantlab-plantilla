@echo off
rem Ejecuta la herramienta lab con el toolchain hermetico de QuantLab (no depende del PATH del sistema).
setlocal
set "QL_ROOT=%~dp0"
set "QL_ROOT=%QL_ROOT:~0,-1%"
if not exist "%QL_ROOT%\.tools\bin\uv.exe" (
  echo [QuantLab] Falta el toolchain. Ejecuta QuantLab-Setup.cmd
  exit /b 1
)
set "PATH=%QL_ROOT%\.tools\bin;%PATH%"
set "UV_PYTHON_INSTALL_DIR=%QL_ROOT%\.tools\python"
set "UV_PYTHON_PREFERENCE=only-managed"
for /f "usebackq delims=" %%v in ("%QL_ROOT%\.python-version") do set "UV_PYTHON=%%v"
set "UV_CACHE_DIR=%LOCALAPPDATA%\QuantLab\uv-cache"
set "UV_NO_CONFIG=1"
set "SOPS_AGE_KEY_FILE=%APPDATA%\QuantLab\age\keys.txt"
set "QUANTLAB_ROOT=%QL_ROOT%"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONSTARTUP="
set "PYTHONNOUSERSITE=1"
set "VIRTUAL_ENV="
set "CONDA_PREFIX="
set "JUPYTER_PATH="
set "JUPYTER_CONFIG_DIR="
"%QL_ROOT%\.tools\bin\uv.exe" run --quiet --project "%QL_ROOT%\tools\lab" lab %*
exit /b %ERRORLEVEL%
