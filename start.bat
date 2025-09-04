@echo off
chcp 65001 >nul

REM AData Stock Cleaning Service V2 启动脚本 (Windows)
REM 支持 MongoDB 和 MySQL 双数据库

setlocal EnableDelayedExpansion

REM 设置颜色代码
set "GREEN=[92m"
set "YELLOW=[93m"
set "RED=[91m"
set "NC=[0m"

REM 日志函数
:log_info
echo %GREEN%[INFO]%NC% %~1
goto :eof

:log_warn
echo %YELLOW%[WARN]%NC% %~1
goto :eof

:log_error
echo %RED%[ERROR]%NC% %~1
goto :eof

REM 检查Python版本
:check_python
python --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Python 未安装"
    exit /b 1
)

python -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if errorlevel 1 (
    call :log_error "需要Python 3.8或更高版本"
    exit /b 1
)

for /f "tokens=*" %%a in ('python -c "import sys; print('.'.join(map(str, sys.version_info[:2])))"') do set PYTHON_VERSION=%%a
call :log_info "Python版本: !PYTHON_VERSION!"
goto :eof

REM 检查并创建虚拟环境
:setup_venv
if not exist "venv" (
    call :log_info "创建虚拟环境..."
    python -m venv venv
)

call :log_info "激活虚拟环境..."
call venv\Scripts\activate.bat

call :log_info "升级pip..."
python -m pip install --upgrade pip
goto :eof

REM 安装依赖
:install_deps
call :log_info "安装Python依赖..."
pip install -r requirements.txt
goto :eof

REM 检查环境配置
:check_env
if not exist ".env" (
    if exist ".env.example" (
        call :log_warn ".env文件不存在，从.env.example复制..."
        copy .env.example .env >nul
        call :log_warn "请编辑.env文件配置数据库连接信息"
    ) else (
        call :log_error ".env和.env.example文件都不存在"
        exit /b 1
    )
)
goto :eof

REM 显示帮助信息
:show_help
echo AData Stock Cleaning Service V2 启动脚本 (Windows)
echo.
echo 用法: %~nx0 [命令] [选项]
echo.
echo 命令:
echo   serve              启动Web服务 (默认)
echo   cli                进入CLI模式
echo   status             检查服务状态
echo   clean              清洗数据
echo   setup              初始化环境
echo   help               显示此帮助信息
echo.
echo Web服务选项:
echo   --host HOST        服务器地址 (默认: 0.0.0.0)
echo   --port PORT        服务器端口 (默认: 8000)
echo   --reload           启用热重载
echo.
echo 清洗数据选项:
echo   --data-type TYPE   数据类型: stock_info, stock_market, stock_current
echo   --stock-codes      股票代码列表，用逗号分隔
echo   --start-date       开始日期 (YYYY-MM-DD)
echo   --end-date         结束日期 (YYYY-MM-DD)
echo   --force            强制更新已存在的数据
echo.
echo 示例:
echo   %~nx0 serve --port 8080
echo   %~nx0 clean --data-type stock_info
echo   %~nx0 clean --data-type stock_market --start-date 2024-01-01
goto :eof

REM 主函数
:main
set "command=%~1"
if "%command%"=="" set "command=serve"

if "%command%"=="help" goto show_help
if "%command%"=="-h" goto show_help
if "%command%"=="--help" goto show_help

if "%command%"=="setup" (
    call :log_info "开始环境初始化..."
    call :check_python
    if errorlevel 1 exit /b 1
    call :setup_venv
    call :install_deps
    call :check_env
    if errorlevel 1 exit /b 1
    call :log_info "环境初始化完成！"
    goto :eof
)

if "%command%"=="serve" (
    call :log_info "启动Web服务..."
    call :check_python
    if errorlevel 1 exit /b 1
    
    REM 检查虚拟环境
    if exist "venv" call venv\Scripts\activate.bat
    
    call :check_env
    if errorlevel 1 exit /b 1
    python main.py serve %*
    goto :eof
)

if "%command%"=="cli" (
    call :log_info "进入CLI模式..."
    call :check_python
    if errorlevel 1 exit /b 1
    
    REM 检查虚拟环境
    if exist "venv" call venv\Scripts\activate.bat
    
    call :check_env
    if errorlevel 1 exit /b 1
    python main.py %*
    goto :eof
)

if "%command%"=="status" (
    call :check_python
    if errorlevel 1 exit /b 1
    
    REM 检查虚拟环境
    if exist "venv" call venv\Scripts\activate.bat
    
    call :check_env
    if errorlevel 1 exit /b 1
    python main.py status
    goto :eof
)

if "%command%"=="clean" (
    call :log_info "启动数据清洗..."
    call :check_python
    if errorlevel 1 exit /b 1
    
    REM 检查虚拟环境
    if exist "venv" call venv\Scripts\activate.bat
    
    call :check_env
    if errorlevel 1 exit /b 1
    python main.py clean %*
    goto :eof
)

call :log_error "未知命令: %command%"
echo.
call :show_help
exit /b 1

REM 运行主函数
call :main %*