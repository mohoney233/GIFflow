@echo off
chcp 65001
echo ==========================================
echo   🎬 GIFflow - 动图处理工具
echo ==========================================
echo.

REM 检查是否存在可执行文件
if exist "dist\GIFflow.exe" (
    echo 🚀 启动 GIFflow.exe ...
    start "" "dist\GIFflow.exe"
    echo ✅ GIFflow 已启动！
    timeout 3 > nul
    exit /b 0
)

echo 📦 可执行文件不存在，尝试从源码启动...
echo.

REM 检查Python是否安装
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 错误: 未找到Python，请先安装Python 3.9或更高版本
    echo 📥 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查main.py是否存在
if not exist "main.py" (
    echo ❌ 错误: 未找到 main.py 文件
    echo 📁 请确保在 GIFflow 项目目录中运行此脚本
    pause
    exit /b 1
)

REM 检查是否存在虚拟环境
if not exist "venv" (
    echo 🔧 创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ❌ 创建虚拟环境失败
        pause
        exit /b 1
    )
)

echo 🔌 激活虚拟环境...
call venv\Scripts\activate.bat

REM 检查并安装依赖
echo 📦 检查依赖包...
pip install -r requirements.txt --quiet

if %errorlevel% neq 0 (
    echo 🔄 依赖安装失败，尝试使用国内镜像源...
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/ --quiet
)

echo 🚀 启动 GIFflow...
python main.py

REM 如果程序异常退出，暂停以便查看错误信息
if %errorlevel% neq 0 (
    echo.
    echo ❌ 程序异常退出，错误代码: %errorlevel%
    pause
)

echo 🔌 清理虚拟环境...
deactivate

echo.
echo ✅ GIFflow 已退出
timeout 2 > nul
