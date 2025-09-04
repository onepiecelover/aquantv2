#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MySQL 数据库备份管理工具
"""
import os
import sys
import subprocess
import gzip
from datetime import datetime
from pathlib import Path
import click
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class MySQLBackupManager:
    """MySQL 备份管理器"""
    
    def __init__(self):
        self.host = os.getenv('MYSQL_HOST', 'localhost')
        self.port = os.getenv('MYSQL_PORT', '3306')
        self.user = os.getenv('MYSQL_USER', 'root')
        self.password = os.getenv('MYSQL_PASSWORD', '')
        self.database = os.getenv('MYSQL_DATABASE', 'adata_stocks_v2')
        self.backup_dir = Path('./backups')
        
        # 创建备份目录
        self.backup_dir.mkdir(exist_ok=True)
    
    def log_info(self, message):
        """输出信息日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"\033[32m[{timestamp}]\033[0m {message}")
    
    def log_error(self, message):
        """输出错误日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"\033[31m[{timestamp}]\033[0m {message}")
    
    def log_warn(self, message):
        """输出警告日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"\033[33m[{timestamp}]\033[0m {message}")
    
    def check_mysqldump(self):
        """检查 mysqldump 是否可用"""
        try:
            subprocess.run(['mysqldump', '--version'], 
                         capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def test_connection(self):
        """测试数据库连接"""
        try:
            cmd = [
                'mysql',
                f'-h{self.host}',
                f'-P{self.port}',
                f'-u{self.user}',
                f'-p{self.password}',
                '-e', 'SELECT 1;',
                self.database
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                self.log_info("✅ 数据库连接测试成功")
                return True
            else:
                self.log_error(f"❌ 数据库连接失败: {result.stderr}")
                return False
                
        except Exception as e:
            self.log_error(f"❌ 连接测试异常: {e}")
            return False
    
    def get_database_info(self):
        """获取数据库信息"""
        try:
            # 获取数据库大小
            cmd = [
                'mysql',
                f'-h{self.host}',
                f'-P{self.port}',
                f'-u{self.user}',
                f'-p{self.password}',
                '-e',
                f"""SELECT 
                    table_schema AS 'Database',
                    ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)',
                    COUNT(*) AS 'Tables'
                FROM information_schema.tables 
                WHERE table_schema = '{self.database}'
                GROUP BY table_schema;""",
                self.database
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                self.log_info("📊 数据库信息:")
                for line in result.stdout.strip().split('\n'):
                    if line and not line.startswith('Database'):
                        self.log_info(f"   {line}")
            
            # 获取表列表
            cmd = [
                'mysql',
                f'-h{self.host}',
                f'-P{self.port}',
                f'-u{self.user}',
                f'-p{self.password}',
                '-e', 'SHOW TABLES;',
                self.database
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                tables = result.stdout.strip().split('\n')[1:]  # 跳过标题行
                self.log_info(f"📋 数据表 ({len(tables)} 个):")
                for table in tables[:10]:  # 只显示前10个表
                    self.log_info(f"   - {table}")
                if len(tables) > 10:
                    self.log_info(f"   ... 还有 {len(tables) - 10} 个表")
                    
        except Exception as e:
            self.log_warn(f"获取数据库信息失败: {e}")
    
    def backup_database(self, compress=True, structure_only=False, data_only=False):
        """备份数据库"""
        if not self.check_mysqldump():
            self.log_error("❌ mysqldump 命令不可用")
            self.log_info("安装方法:")
            self.log_info("  macOS: brew install mysql-client")
            self.log_info("  Ubuntu: sudo apt-get install mysql-client")
            return False
        
        # 生成备份文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_type = ""
        if structure_only:
            backup_type = "_structure"
        elif data_only:
            backup_type = "_data"
        
        backup_filename = f"{self.database}_backup{backup_type}_{timestamp}.sql"
        backup_path = self.backup_dir / backup_filename
        
        self.log_info(f"🚀 开始备份数据库: {self.database}")
        self.log_info(f"📁 备份文件: {backup_path}")
        
        # 构建 mysqldump 命令
        cmd = [
            'mysqldump',
            f'-h{self.host}',
            f'-P{self.port}',
            f'-u{self.user}',
            f'-p{self.password}',
        ]
        
        # 添加备份选项
        if structure_only:
            cmd.extend(['--no-data', '--routines', '--triggers', '--events'])
        elif data_only:
            cmd.extend(['--no-create-info', '--skip-triggers'])
        else:
            cmd.extend([
                '--single-transaction',
                '--routines',
                '--triggers', 
                '--events',
                '--hex-blob',
                '--add-drop-database',
                '--create-options'
            ])
        
        cmd.append(self.database)
        
        try:
            # 执行备份
            with open(backup_path, 'w') as f:
                result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                self.log_info("✅ 数据库备份成功！")
                
                # 显示文件大小
                file_size = backup_path.stat().st_size / (1024 * 1024)
                self.log_info(f"📦 备份文件大小: {file_size:.2f} MB")
                
                # 压缩备份文件
                if compress:
                    self.log_info("🗜️  正在压缩备份文件...")
                    compressed_path = backup_path.with_suffix('.sql.gz')
                    
                    with open(backup_path, 'rb') as f_in:
                        with gzip.open(compressed_path, 'wb') as f_out:
                            f_out.writelines(f_in)
                    
                    # 删除原始文件
                    backup_path.unlink()
                    
                    compressed_size = compressed_path.stat().st_size / (1024 * 1024)
                    compression_ratio = (1 - compressed_size / file_size) * 100
                    
                    self.log_info(f"✅ 压缩完成！")
                    self.log_info(f"📦 压缩后大小: {compressed_size:.2f} MB")
                    self.log_info(f"🔄 压缩率: {compression_ratio:.1f}%")
                    self.log_info(f"📁 最终文件: {compressed_path}")
                
                return True
                
            else:
                self.log_error(f"❌ 备份失败: {result.stderr}")
                if backup_path.exists():
                    backup_path.unlink()
                return False
                
        except Exception as e:
            self.log_error(f"❌ 备份过程异常: {e}")
            if backup_path.exists():
                backup_path.unlink()
            return False
    
    def list_backups(self):
        """列出所有备份文件"""
        backups = list(self.backup_dir.glob('*.sql*'))
        if not backups:
            self.log_info("📁 没有找到备份文件")
            return
        
        self.log_info(f"📋 找到 {len(backups)} 个备份文件:")
        
        # 按修改时间排序
        backups.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        for backup in backups:
            stat = backup.stat()
            size = stat.st_size / (1024 * 1024)
            mtime = datetime.fromtimestamp(stat.st_mtime)
            self.log_info(f"   📄 {backup.name}")
            self.log_info(f"      大小: {size:.2f} MB")
            self.log_info(f"      时间: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def restore_database(self, backup_file):
        """恢复数据库"""
        backup_path = Path(backup_file)
        if not backup_path.exists():
            # 尝试在备份目录中查找
            backup_path = self.backup_dir / backup_file
            if not backup_path.exists():
                self.log_error(f"❌ 备份文件不存在: {backup_file}")
                return False
        
        self.log_info(f"🔄 开始恢复数据库: {self.database}")
        self.log_info(f"📁 备份文件: {backup_path}")
        
        # 警告用户
        self.log_warn("⚠️  警告: 此操作将覆盖现有数据库！")
        confirm = input("确认继续? (yes/NO): ")
        if confirm.lower() != 'yes':
            self.log_info("操作已取消")
            return False
        
        try:
            cmd = [
                'mysql',
                f'-h{self.host}',
                f'-P{self.port}',
                f'-u{self.user}',
                f'-p{self.password}',
                self.database
            ]
            
            # 处理压缩文件
            if backup_path.suffix == '.gz':
                with gzip.open(backup_path, 'rt') as f:
                    result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, text=True)
            else:
                with open(backup_path, 'r') as f:
                    result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                self.log_info("✅ 数据库恢复成功！")
                return True
            else:
                self.log_error(f"❌ 恢复失败: {result.stderr}")
                return False
                
        except Exception as e:
            self.log_error(f"❌ 恢复过程异常: {e}")
            return False

@click.group()
def cli():
    """MySQL 数据库备份管理工具"""
    pass

@cli.command()
@click.option('--compress/--no-compress', default=True, help='是否压缩备份文件')
@click.option('--structure-only', is_flag=True, help='只备份结构，不备份数据')
@click.option('--data-only', is_flag=True, help='只备份数据，不备份结构')
def backup(compress, structure_only, data_only):
    """备份数据库"""
    manager = MySQLBackupManager()
    
    print("🗄️  MySQL 数据库备份工具")
    print("=" * 40)
    
    # 显示配置信息
    manager.log_info(f"📋 配置信息:")
    manager.log_info(f"   主机: {manager.host}:{manager.port}")
    manager.log_info(f"   用户: {manager.user}")
    manager.log_info(f"   数据库: {manager.database}")
    
    # 测试连接
    if not manager.test_connection():
        return
    
    # 获取数据库信息
    manager.get_database_info()
    
    # 执行备份
    success = manager.backup_database(
        compress=compress,
        structure_only=structure_only,
        data_only=data_only
    )
    
    if success:
        print("\n🎉 备份操作完成！")
    else:
        print("\n❌ 备份操作失败！")
        sys.exit(1)

@cli.command()
def list():
    """列出所有备份文件"""
    manager = MySQLBackupManager()
    print("📋 备份文件列表")
    print("=" * 40)
    manager.list_backups()

@cli.command()
@click.argument('backup_file')
def restore(backup_file):
    """恢复数据库"""
    manager = MySQLBackupManager()
    print("🔄 数据库恢复工具")
    print("=" * 40)
    manager.restore_database(backup_file)

@cli.command()
def info():
    """显示数据库信息"""
    manager = MySQLBackupManager()
    print("📊 数据库信息")
    print("=" * 40)
    
    if manager.test_connection():
        manager.get_database_info()

if __name__ == '__main__':
    cli()