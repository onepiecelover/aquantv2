#!/bin/bash
# 快速 MySQL 备份脚本

echo "🚀 快速 MySQL 数据库备份"
echo "=========================="

# 默认参数
CONTAINER_NAME="mysql8-aquant"
DATABASE="adata_stocks_v2"
USER="root"
PASSWORD="angle123"

# 检查容器是否运行
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "❌ 错误: Docker 容器 '${CONTAINER_NAME}' 未运行"
    echo "请先启动 MySQL 容器："
    echo "  docker start ${CONTAINER_NAME}"
    exit 1
fi

echo "✅ Docker 容器正在运行"

# 创建备份目录
mkdir -p backups

# 生成备份文件名
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="backups/${DATABASE}_backup_${TIMESTAMP}.sql.gz"

echo "📁 备份文件: $BACKUP_FILE"
echo "📤 开始备份..."

# 执行备份并压缩
if docker exec $CONTAINER_NAME mysqldump -u$USER -p$PASSWORD \
    --single-transaction --routines --triggers --events \
    --hex-blob --add-drop-database --create-options \
    $DATABASE | gzip > "$BACKUP_FILE"; then
    
    # 显示结果
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "✅ 备份完成！"
    echo "📦 文件大小: $SIZE"
    echo "📁 保存位置: $BACKUP_FILE"
    
    # 清理旧备份（保留最近5个）
    echo "🧹 清理旧备份文件..."
    ls -1t backups/${DATABASE}_backup_*.sql.gz 2>/dev/null | tail -n +6 | xargs -r rm
    
    REMAINING=$(ls -1 backups/${DATABASE}_backup_*.sql.gz 2>/dev/null | wc -l)
    echo "📊 当前保留 $REMAINING 个备份文件"
    
else
    echo "❌ 备份失败！"
    rm -f "$BACKUP_FILE"
    exit 1
fi

echo "🎉 备份操作完成！"