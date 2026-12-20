@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title opencodefree2api v1.0.0

set "PY_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_CMD=py -3"
)
if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
)
if not defined PY_CMD (
    echo [错误] 未找到 Python 3.10 或更高版本。
    echo 请先安装 Python 3.10+，安装时勾选 "Add Python to PATH"，然后重新双击 run.bat。
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 正在创建虚拟环境 .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败。请确认 Python 安装完整，并检查当前目录是否可写。
        pause
        exit /b 1
    )
) else (
    echo [1/3] 已存在虚拟环境 .venv。
)

set "VENV_PY=.venv\Scripts\python.exe"
"%VENV_PY%" -c "import fastapi, uvicorn, httpx, psutil" >nul 2>nul
if errorlevel 1 (
    echo [2/3] 正在安装依赖（fastapi、uvicorn、httpx、psutil）...
    "%VENV_PY%" -m pip install --disable-pip-version-check --timeout 30 --retries 1 -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        echo [提示] 清华镜像安装失败，改用默认 PyPI 源重试 ...
        "%VENV_PY%" -m pip install --disable-pip-version-check --timeout 30 --retries 1 -r requirements.txt
        if errorlevel 1 (
            echo [错误] 依赖安装失败。请检查网络，或手动执行：
            echo        .venv\Scripts\python.exe -m pip install -r requirements.txt
            pause
            exit /b 1
        )
    )
) else (
    echo [2/3] 依赖已安装，跳过安装。
)

echo [3/3] 正在启动 opencodefree2api v1.0.0 ...
"%VENV_PY%" app.py
set "APP_EXIT=%errorlevel%"
if not "%APP_EXIT%"=="0" (
    echo.
    echo [错误] 程序异常退出，退出码 %APP_EXIT%。请查看上方日志。
    pause
)
endlocal
exit /b %APP_EXIT%
