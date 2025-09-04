#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Docker MySQL 数据库备份工具
"""
import os
import subprocess
import gzip
from datetime import datetime
from pathlib import Path
import click

class DockerMySQLBackup:
    """Docker MySQL 备份管理器"""
    
    def __init__(self, container_name="mysql8-aquant"):
        self.container_name = container_name
        self.backup_dir = Path('./backups')
        self.backup_dir.mkdir(exist_ok=True)
        
        # 从 .env 读取数据库信息
        self.database = os.getenv('MYSQL_DATABASE', 'adata_stocks_v2')
        self.user = os.getenv('MYSQL_USER', 'root')
        self.password = os.getenv('MYSQL_PASSWORD', 'root123')
    
    def log_info(self, message):
        """输出信息日志"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"\033[32m[{timestamp}]\033[0m {message}")
    
    def log_error(self, message):
        """输出错误日志"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"\033[31m[{timestamp}]\033[0m {message}")
    
    def log_warn(self, message):
        """输出警告日志"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"\033[33m[{timestamp}]\033[0m {message}")
    
    def check_docker_container(self):
        """检查 Docker 容器是否运行"""
        try:
            cmd = ['docker', 'ps', '--format', '{{.Names}}']
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            containers = result.stdout.strip().split('\n')
            
            if self.container_name in containers:
                self.log_info(f"✅ Docker 容器 '{self.container_name}' 正在运行")
                return True
            else:
                self.log_error(f"❌ Docker 容器 '{self.container_name}' 未运行")
                self.log_info("可用容器:")
                for container in containers:
                    if container and 'mysql' in container.lower():
                        self.log_info(f"   - {container}")
                return False
                
        except subprocess.CalledProcessError as e:
            self.log_error(f"❌ 检查 Docker 容器失败: {e}")
            return False
    
    def get_database_info(self):
        """获取数据库信息"""
        try:
            # 获取数据库大小和表数量
            sql = f"""
            SELECT 
                table_schema AS 'Database',
                ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size_MB',
                COUNT(*) AS 'Tables'
            FROM information_schema.tables 
            WHERE table_schema = '{self.database}'
            GROUP BY table_schema;
            """
            
            cmd = [
                'docker', 'exec', self.container_name,
                'mysql', f'-u{self.user}', f'-p{self.password}',
                '-e', sql
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    data = lines[1].split('\t')
                    self.log_info(f"📊 数据库信息:")
                    self.log_info(f"   - 数据库: {data[0]}")
                    self.log_info(f"   - 大小: {data[1]} MB")
                    self.log_info(f"   - 表数量: {data[2]} 个")
                else:
                    self.log_warn("数据库为空或不存在")
            
            # 获取表列表
            cmd = [
                'docker', 'exec', self.container_name,
                'mysql', f'-u{self.user}', f'-p{self.password}',
                self.database, '-e', 'SHOW TABLES;'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                tables = result.stdout.strip().split('\n')[1:]  # 跳过标题行
                if tables and tables[0]:  # 检查是否有表
                    self.log_info(f"📋 数据表 ({len(tables)} 个):")
                    for i, table in enumerate(tables[:10]):  # 只显示前10个
                        self.log_info(f"   {i+1:2d}. {table}")
                    if len(tables) > 10:
                        self.log_info(f"   ... 还有 {len(tables) - 10} 个表")
                
        except Exception as e:
            self.log_warn(f"获取数据库信息失败: {e}")
    
    def backup_database(self, compress=True):
        """备份数据库"""
        if not self.check_docker_container():
            return False
        
        # 生成备份文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"{self.database}_docker_backup_{timestamp}.sql"
        backup_path = self.backup_dir / backup_filename
        
        self.log_info(f"🚀 开始备份数据库: {self.database}")
        self.log_info(f"📁 备份文件: {backup_path}")
        
        try:
            # 使用 docker exec 执行 mysqldump
            cmd = [
                'docker', 'exec', self.container_name,
                'mysqldump', f'-u{self.user}', f'-p{self.password}',
                '--single-transaction',
                '--routines',
                '--triggers',
                '--events', 
                '--hex-blob',
                '--add-drop-database',
                '--create-options',
                self.database
            ]
            
            self.log_info("📤 正在执行 mysqldump...")
            
            # 执行备份
            with open(backup_path, 'w') as f:
                result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                self.log_info("✅ 数据库备份成功！")
                
                # 显示文件大小
                file_size = backup_path.stat().st_size / (1024 * 1024)
                self.log_info(f"📦 备份文件大小: {file_size:.2f} MB")
                
                # 压缩备份文件
                if compress and file_size > 1:  # 大于1MB时才压缩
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
        backups = list(self.backup_dir.glob('*backup*.sql*'))
        if not backups:
            self.log_info("📁 没有找到备份文件")
            return
        
        self.log_info(f"📋 找到 {len(backups)} 个备份文件:")
        
        # 按修改时间排序（最新的在前）
        backups.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        for i, backup in enumerate(backups, 1):
            stat = backup.stat()
            size = stat.st_size / (1024 * 1024)
            mtime = datetime.fromtimestamp(stat.st_mtime)
            
            self.log_info(f"   {i:2d}. 📄 {backup.name}")
            self.log_info(f"       💾 大小: {size:.2f} MB")
            self.log_info(f"       🕐 时间: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def restore_database(self, backup_file):
        """恢复数据库"""
        backup_path = Path(backup_file)
        if not backup_path.exists():
            # 尝试在备份目录中查找
            backup_path = self.backup_dir / backup_file
            if not backup_path.exists():
                self.log_error(f"❌ 备份文件不存在: {backup_file}")
                return False
        
        if not self.check_docker_container():
            return False
        
        self.log_info(f"🔄 开始恢复数据库: {self.database}")
        self.log_info(f"📁 备份文件: {backup_path}")
        
        # 警告用户
        self.log_warn("⚠️  警告: 此操作将覆盖现有数据库！")
        try:
            confirm = input("确认继续? (输入 'yes' 继续): ")
            if confirm.lower() != 'yes':
                self.log_info("操作已取消")
                return False
        except KeyboardInterrupt:
            self.log_info("\n操作已取消")
            return False
        
        try:
            # 准备恢复命令
            if backup_path.suffix == '.gz':
                # 处理压缩文件：先解压然后通过管道传递
                cmd = f"gunzip -c {backup_path} | docker exec -i {self.container_name} mysql -u{self.user} -p{self.password} {self.database}"
            else:
                # 处理普通文件
                cmd = f"cat {backup_path} | docker exec -i {self.container_name} mysql -u{self.user} -p{self.password} {self.database}"
            
            self.log_info("📥 正在恢复数据...")
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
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
    """Docker MySQL 数据库备份管理工具"""
    pass

@cli.command()
@click.option('--compress/--no-compress', default=True, help='是否压缩备份文件')
@click.option('--container', default='mysql8-aquant', help='MySQL 容器名称')
def backup(compress, container):
    """备份数据库"""
    backup_manager = DockerMySQLBackup(container)
    
    print("🐳 Docker MySQL 备份工具")
    print("=" * 40)
    
    # 显示配置信息
    backup_manager.log_info(f"📋 配置信息:")
    backup_manager.log_info(f"   容器: {backup_manager.container_name}")
    backup_manager.log_info(f"   用户: {backup_manager.user}")
    backup_manager.log_info(f"   数据库: {backup_manager.database}")
    
    # 获取数据库信息
    backup_manager.get_database_info()
    
    # 执行备份
    success = backup_manager.backup_database(compress=compress)
    
    if success:
        print("\n🎉 备份操作完成！")
    else:
        print("\n❌ 备份操作失败！")

@cli.command('list-backups')
@click.option('--container', default='mysql8-aquant', help='MySQL 容器名称')
def list_backups_cmd(container):
    """列出所有备份文件"""
    backup_manager = DockerMySQLBackup(container)
    print("📋 Docker MySQL 备份文件列表")
    print("=" * 40)
    backup_manager.list_backups()

@cli.command()
@click.argument('backup_file')
@click.option('--container', default='mysql8-aquant', help='MySQL 容器名称')
def restore(backup_file, container):
    """恢复数据库"""
    backup_manager = DockerMySQLBackup(container)
    print("🔄 Docker MySQL 数据库恢复工具")
    print("=" * 40)
    backup_manager.restore_database(backup_file)

@cli.command()
@click.option('--container', default='mysql8-aquant', help='MySQL 容器名称')
def info(container):
    """显示数据库信息"""
    backup_manager = DockerMySQLBackup(container)
    print("📊 Docker MySQL 数据库信息")
    print("=" * 40)
    
    if backup_manager.check_docker_container():
        backup_manager.get_database_info()

if __name__ == '__main__':
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    cli()