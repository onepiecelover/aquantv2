#!/bin/bash
# -*- coding: utf-8 -*-
"""
多核心股票数据处理启动脚本
"""

echo "🚀 启动多线程股票数据处理服务"
echo "=================================="

# 设置工作目录
cd "$(dirname "$0")"

# 加载环境变量
if [ -f .env ]; then
    echo "📋 加载配置文件 .env"
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "⚠️ 未找到 .env 文件，使用默认配置"
    export MAX_WORKERS=4
    export THREAD_BATCH_SIZE=8
fi

# 显示配置
echo "🔧 多线程配置:"
echo "   - MAX_WORKERS: $MAX_WORKERS"
echo "   - THREAD_BATCH_SIZE: $THREAD_BATCH_SIZE"
echo "   - DATABASE_TYPE: $DATABASE_TYPE"

# 检查Python版本
python3 --version
echo "💻 CPU核心数: $(python3 -c "import multiprocessing; print(multiprocessing.cpu_count())")"

# 根据参数选择操作
case "$1" in
    "test")
        echo ""
        echo "🧪 运行多线程测试..."
        python3 simple_thread_test.py
        ;;
    "serve")
        echo ""
        echo "🌐 启动Web服务..."
        python3 -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
        ;;
    "clean")
        echo ""
        echo "🧹 启动数据清洗任务..."
        shift  # 移除第一个参数
        python3 main.py clean "$@"
        ;;
    "status")
        echo ""
        echo "📊 检查服务状态..."
        python3 main.py status
        ;;
    *)
        echo ""
        echo "📖 用法说明:"
        echo "   $0 test              - 运行多线程性能测试"
        echo "   $0 serve             - 启动Web服务"
        echo "   $0 clean [选项]      - 运行数据清洗"
        echo "   $0 status            - 检查服务状态"
        echo ""
        echo "📝 数据清洗示例:"
        echo "   $0 clean --data-type stock_market --skip-existing"
        echo "   $0 clean --data-type stock_info --force"
        ;;
esac