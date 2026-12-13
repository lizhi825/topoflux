@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo 请先安装 Python 3.10 或更新版本，并将 Python 添加到 PATH。
  pause
  exit /b 1
)
python -c "import numpy, scipy, matplotlib, tkinter" >nul 2>nul
if errorlevel 1 (
  echo 正在安装 LZH-TOS 运行依赖...
  python -m pip install numpy scipy matplotlib
  if errorlevel 1 (
    echo 依赖安装失败，请检查 Python pip 配置后重试。
    pause
    exit /b 1
  )
)
python run_gui.py
pause
