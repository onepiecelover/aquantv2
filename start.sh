#!/bin/bash

# AData Stock Cleaning Service V2 启动脚本
# 支持 MongoDB 和 MySQL 双数据库

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Python版本
check_python() {
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 未安装"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    log_info "Python版本: $PYTHON_VERSION"
    
    if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
        log_error "需要Python 3.8或更高版本"
        exit 1
    fi
}

# 检查并创建虚拟环境
setup_venv() {
    if [ ! -d "venv" ]; then
        log_info "创建虚拟环境..."
        python3 -m venv venv
    fi
    
    log_info "激活虚拟环境..."
    source venv/bin/activate
    
    log_info "升级pip..."
    pip install --upgrade pip
}

# 安装依赖
install_deps() {
    log_info "安装Python依赖..."
    pip install -r requirements.txt
}

# 检查环境配置
check_env() {
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            log_warn ".env文件不存在，从.env.example复制..."
            cp .env.example .env
            log_warn "请编辑.env文件配置数据库连接信息"
        else
            log_error ".env和.env.example文件都不存在"
            exit 1
        fi
    fi
}

# 检查数据库连接
check_database() {
    log_info "检查数据库连接..."
    python3 main.py status
    if [ $? -ne 0 ]; then
        log_error "数据库连接失败，请检查配置"
        exit 1
    fi
}

# 显示帮助信息
show_help() {
    echo "AData Stock Cleaning Service V2 启动脚本"
    echo ""
    echo "用法: $0 [命令] [选项]"
    echo ""
    echo "命令:"
    echo "  serve              启动Web服务 (默认)"
    echo "  cli                进入CLI模式"
    echo "  status             检查服务状态"
    echo "  clean              清洗数据"
    echo "  setup              初始化环境"
    echo "  help               显示此帮助信息"
    echo ""
    echo "Web服务选项:"
    echo "  --host HOST        服务器地址 (默认: 0.0.0.0)"
    echo "  --port PORT        服务器端口 (默认: 8000)"
    echo "  --reload           启用热重载"
    echo ""
    echo "清洗数据选项:"
    echo "  --data-type TYPE   数据类型: stock_info, stock_market, stock_current"
    echo "  --stock-codes      股票代码列表，用逗号分隔"
    echo "  --start-date       开始日期 (YYYY-MM-DD)"
    echo "  --end-date         结束日期 (YYYY-MM-DD)"
    echo "  --force            强制更新已存在的数据"
    echo ""
    echo "示例:"
    echo "  $0 serve --port 8080"
    echo "  $0 clean --data-type stock_info"
    echo "  $0 clean --data-type stock_market --start-date 2024-01-01"
}

# 主函数
main() {
    local command=${1:-serve}
    
    case $command in
        "help"|"-h"|"--help")
            show_help
            exit 0
            ;;
        "setup")
            log_info "开始环境初始化..."
            check_python
            setup_venv
            install_deps
            check_env
            log_info "环境初始化完成！"
            ;;
        "serve")
            shift
            log_info "启动Web服务..."
            check_python
            
            # 检查虚拟环境
            if [ -d "venv" ]; then
                source venv/bin/activate
            fi
            
            check_env
            python3 main.py serve "$@"
            ;;
        "cli")
            shift
            log_info "进入CLI模式..."
            check_python
            
            # 检查虚拟环境
            if [ -d "venv" ]; then
                source venv/bin/activate
            fi
            
            check_env
            python3 main.py "$@"
            ;;
        "status")
            check_python
            
            # 检查虚拟环境
            if [ -d "venv" ]; then
                source venv/bin/activate
            fi
            
            check_env
            python3 main.py status
            ;;
        "clean")
            shift
            log_info "启动数据清洗..."
            check_python
            
            # 检查虚拟环境
            if [ -d "venv" ]; then
                source venv/bin/activate
            fi
            
            check_env
            python3 main.py clean "$@"
            ;;
        *)
            log_error "未知命令: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# 捕获Ctrl+C
trap 'log_info "正在停止服务..."; exit 0' SIGINT SIGTERM

# 运行主函数
main "$@"