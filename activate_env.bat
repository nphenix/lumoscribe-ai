@echo off
REM 项目环境激活脚本
REM 使用方法：双击运行或在命令行中执行

echo 正在激活Lumoscribe AI项目环境...
echo 环境路径: C:\Users\nphen\.conda\envs\lumoscribe-ai

REM 检查conda是否可用
conda --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到conda命令，请确保已安装Miniconda或Anaconda
    echo 按任意键退出...
    pause >nul
    exit /b 1
)

REM 激活项目环境
call conda activate lumoscribe-ai

if errorlevel 1 (
    echo 错误：无法激活环境，可能需要先创建环境
    echo 请运行 'conda env create -f environment.yml' 来创建环境
    echo 按任意键退出...
    pause >nul
    exit /b 1
)

echo 环境激活成功！
echo 当前环境: %CONDA_DEFAULT_ENV%
echo Python版本: 
python --version

echo.
echo 环境已准备就绪，可以开始开发工作。
echo 按任意键继续...
pause >nul