#!/bin/bash
# -*- coding: utf-8 -*-
# MySQL 数据库备份脚本

# 颜色输出函数
log_info() {
    echo -e "\033[32m[INFO]\033[0m $1"
}

log_warn() {
    echo -e "\033[33m[WARN]\033[0m $1"
}

log_error() {
    echo -e "\033[31m[ERROR]\033[0m $1"
}

echo "🗄️  MySQL 数据库备份工具"
echo "=================================="

# 从 .env 文件读取配置
if [ ! -f ".env" ]; then
    log_error ".env 文件不存在"
    exit 1
fi

# 读取MySQL配置
MYSQL_HOST=$(grep MYSQL_HOST .env | grep -v "^#" | cut -d '=' -f2)
MYSQL_PORT=$(grep MYSQL_PORT .env | grep -v "^#" | cut -d '=' -f2)
MYSQL_USER=$(grep MYSQL_USER .env | grep -v "^#" | cut -d '=' -f2)
MYSQL_PASSWORD=$(grep MYSQL_PASSWORD .env | grep -v "^#" | cut -d '=' -f2)
MYSQL_DATABASE=$(grep MYSQL_DATABASE .env | grep -v "^#" | cut -d '=' -f2)

log_info "读取配置信息:"
log_info "  - 主机: $MYSQL_HOST"
log_info "  - 端口: $MYSQL_PORT"
log_info "  - 用户: $MYSQL_USER"
log_info "  - 数据库: $MYSQL_DATABASE"

# 创建备份目录
BACKUP_DIR="./backups"
if [ ! -d "$BACKUP_DIR" ]; then
    mkdir -p "$BACKUP_DIR"
    log_info "创建备份目录: $BACKUP_DIR"
fi

# 生成备份文件名（包含时间戳）
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/${MYSQL_DATABASE}_backup_${TIMESTAMP}.sql"

log_info "开始备份数据库..."
log_info "备份文件: $BACKUP_FILE"

# 检查 mysqldump 是否可用
if ! command -v mysqldump &> /dev/null; then
    log_error "mysqldump 命令不存在，请安装 MySQL 客户端"
    log_info "安装方法："
    log_info "  macOS: brew install mysql-client"
    log_info "  Ubuntu: sudo apt-get install mysql-client"
    log_info "  CentOS: sudo yum install mysql"
    exit 1
fi

# 执行备份
log_info "正在执行 mysqldump..."

# 基本备份命令
MYSQLDUMP_CMD="mysqldump -h$MYSQL_HOST -P$MYSQL_PORT -u$MYSQL_USER -p$MYSQL_PASSWORD $MYSQL_DATABASE"

# 添加备份选项
MYSQLDUMP_CMD="$MYSQLDUMP_CMD --single-transaction --routines --triggers --events --hex-blob --add-drop-database --create-options"

# 执行备份
if $MYSQLDUMP_CMD > "$BACKUP_FILE" 2>/dev/null; then
    log_info "✅ 数据库备份成功！"
    
    # 显示备份文件信息
    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    log_info "备份文件大小: $BACKUP_SIZE"
    log_info "备份文件路径: $BACKUP_FILE"
    exit 0
    # 压缩备份文件（可选）
    if command -v gzip &> /dev/null; then
        log_info "正在压缩备份文件..."
        gzip "$BACKUP_FILE"
        COMPRESSED_FILE="${BACKUP_FILE}.gz"
        COMPRESSED_SIZE=$(du -h "$COMPRESSED_FILE" | cut -f1)
        log_info "✅ 压缩完成！压缩后大小: $COMPRESSED_SIZE"
        log_info "压缩文件路径: $COMPRESSED_FILE"
    fi
    
else
    log_error "❌ 数据库备份失败！"
    log_error "请检查："
    log_error "  1. MySQL 服务是否正在运行"
    log_error "  2. 连接参数是否正确"
    log_error "  3. 用户是否有备份权限"
    
    # 清理失败的备份文件
    if [ -f "$BACKUP_FILE" ]; then
        rm "$BACKUP_FILE"
    fi
    exit 1
fi

echo ""
log_info "🎉 备份操作完成！"