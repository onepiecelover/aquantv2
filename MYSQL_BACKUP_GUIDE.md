# MySQL 数据库备份使用指南

## 📚 备份工具说明

本项目提供了多种 MySQL 数据库备份方案，适用于不同的使用场景。

### 🛠️ 可用工具

| 工具名称 | 适用场景 | 特点 |
|---------|---------|------|
| `quick_backup.sh` | 日常快速备份 | 简单易用，自动清理旧备份 |
| `backup_docker_mysql.py` | 完整功能管理 | 功能丰富，支持恢复 |
| `backup_mysql.sh` | 本地 MySQL | 适用于本地安装的 MySQL |
| `mysql_backup_manager.py` | 高级管理 | 多种备份模式，完整工具集 |

## 🚀 快速开始

### 1. 最简单的备份方式

```bash
# 快速备份（推荐）
./quick_backup.sh
```

### 2. 完整功能备份

```bash
# 查看数据库信息
python3 backup_docker_mysql.py info

# 执行备份
python3 backup_docker_mysql.py backup

# 查看备份列表
python3 backup_docker_mysql.py list-backups

# 恢复数据库
python3 backup_docker_mysql.py restore <备份文件名>
```

## 📁 备份文件管理

### 备份文件命名规则

```
adata_stocks_v2_backup_YYYYMMDD_HHMMSS.sql.gz
```

示例：

- `adata_stocks_v2_backup_20250903_004420.sql.gz`
- `adata_stocks_v2_docker_backup_20250903_004216.sql.gz`

### 备份文件位置

所有备份文件保存在 `./backups/` 目录中。

### 自动清理策略

- `quick_backup.sh` 自动保留最新的 5 个备份文件
- 其他工具需要手动管理备份文件

## 🔧 配置说明

### Docker 环境配置

确保以下 Docker 容器正在运行：

```bash
# 检查容器状态
docker ps | grep mysql

# 启动容器（如果未运行）
docker start mysql8-aquant
```

### 环境变量配置

在 `.env` 文件中配置数据库连接信息：

```bash
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=angle123
MYSQL_DATABASE=adata_stocks_v2
```

## 📊 备份验证

### 查看备份文件内容

```bash
# 查看压缩备份文件的前几行
gunzip -c backups/adata_stocks_v2_backup_20250903_004420.sql.gz | head -20

# 查看备份文件大小
ls -lh backups/
```

### 测试备份完整性

```bash
# 验证 SQL 文件语法
gunzip -c backup_file.sql.gz | mysql --user=root --password=password --execute="source /dev/stdin" test_db
```

## 🔄 数据恢复

### 使用 Python 工具恢复

```bash
# 交互式恢复
python3 backup_docker_mysql.py restore adata_stocks_v2_backup_20250903_004420.sql.gz
```

### 手动恢复

```bash
# 恢复到 Docker MySQL
gunzip -c backups/backup_file.sql.gz | docker exec -i mysql8-aquant mysql -uroot -pangle123 adata_stocks_v2

# 恢复到本地 MySQL
gunzip -c backups/backup_file.sql.gz | mysql -uroot -ppassword adata_stocks_v2
```

## ⚠️ 注意事项

### 安全建议

1. **密码安全**：生产环境中避免在命令行中直接使用密码
2. **权限控制**：确保备份文件的访问权限设置正确
3. **定期验证**：定期验证备份文件的完整性

### 最佳实践

1. **定期备份**：建议每日进行自动备份
2. **异地存储**：重要数据建议备份到云存储
3. **版本管理**：保留多个版本的备份文件

### 常见问题

#### Q: 备份失败怎么办？

A: 检查以下几点：

- Docker 容器是否正在运行
- 数据库连接参数是否正确
- 磁盘空间是否足够
- 用户是否有备份权限

#### Q: 如何设置自动备份？

A: 可以使用 cron 定时任务：

```bash
# 编辑 crontab
crontab -e

# 添加每日凌晨 2 点备份
0 2 * * * cd /path/to/project && ./quick_backup.sh >> backup.log 2>&1
```

#### Q: 备份文件太大怎么办？

A: 可以考虑以下优化：

- 只备份结构：`--structure-only`
- 只备份数据：`--data-only`
- 分表备份：针对大表单独备份
- 使用更高压缩率的工具

## 📈 监控和维护

### 备份状态监控

```bash
# 检查最新备份
ls -lt backups/ | head -5

# 检查备份文件大小趋势
du -sh backups/* | tail -10
```

### 清理策略

```bash
# 清理 30 天前的备份
find backups/ -name "*.sql.gz" -mtime +30 -delete

# 只保留最新 10 个备份
ls -1t backups/*.sql.gz | tail -n +11 | xargs rm
```

## 🎯 总结

选择合适的备份工具：

- **日常使用**：`./quick_backup.sh`
- **完整管理**：`python3 backup_docker_mysql.py`
- **自动化脚本**：集成到 CI/CD 流程中

记住：**备份是数据安全的最后一道防线！** 🛡️
