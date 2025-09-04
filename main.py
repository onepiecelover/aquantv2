#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AData 股票数据清洗服务 V2 - 命令行入口
支持Web服务和CLI模式
"""

import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime, date
from typing import Optional, List

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

try:
    import click
    from loguru import logger
    import uvicorn
except ImportError:
    print("缺少依赖包，请先安装: pip install -r requirements.txt")
    sys.exit(1)

# 本地导入
from config import settings
from models import DataCleaningRequest, DataTypeEnum
from database_factory import db_manager, DatabaseType
from services import data_cleaning_service


def setup_logging():
    """设置日志"""
    # 移除默认处理器
    logger.remove()
    
    # 添加控制台输出
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )
    
    # 添加文件输出
    log_file = Path(settings.log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logger.add(
        settings.log_file,
        level=settings.log_level,
        rotation="1 day",
        retention="30 days",
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )


@click.group()
@click.option('--debug', is_flag=True, help='启用调试模式')
@click.option('--db-type', type=click.Choice(['mongodb', 'mysql']), help='数据库类型')
def cli(debug, db_type):
    """AData 股票数据清洗服务 V2"""
    # 设置调试模式
    if debug:
        settings.debug = True
        settings.log_level = "DEBUG"
    
    # 设置数据库类型
    if db_type:
        settings.database_type = db_type
    
    # 设置日志
    setup_logging()
    
    logger.info(f"AData Stock Cleaning Service V2 - {settings.app_version}")
    logger.info(f"数据库类型: {settings.database_type}")


@cli.command()
@click.option('--host', default=settings.host, help='服务器地址')
@click.option('--port', default=settings.port, help='服务器端口')
@click.option('--reload', is_flag=True, help='启用热重载')
def serve(host, port, reload):
    """启动Web服务"""
    logger.info(f"启动Web服务: http://{host}:{port}")
    logger.info(f"API文档: http://{host}:{port}/docs")
    
    uvicorn.run(
        "app:app",
        host=host,
        port=port,
        reload=reload or settings.debug,
        log_level=settings.log_level.lower()
    )


@cli.command()
@click.option('--data-type', 
              type=click.Choice(['stock_info', 'stock_market', 'stock_current']),
              required=True,
              help='数据类型')
@click.option('--stock-codes', help='股票代码列表，用逗号分隔')
@click.option('--start-date', help='开始日期 (YYYY-MM-DD)')
@click.option('--end-date', help='结束日期 (YYYY-MM-DD)')
@click.option('--k-type', default=1, help='K线类型：1.日；2.周；3.月')
@click.option('--adjust-type', default=1, help='复权类型：0.不复权；1.前复权；2.后复权')
@click.option('--force', is_flag=True, help='强制更新已存在的数据')
@click.option('--skip-existing', is_flag=True, default=True, help='跳过已存在的数据（默认开启）')
def clean(data_type, stock_codes, start_date, end_date, k_type, adjust_type, force, skip_existing):
    """执行数据清洗任务"""
    async def run_cleaning():
        try:
            # 初始化数据库
            db_type = DatabaseType.MONGODB if settings.database_type.lower() == "mongodb" else DatabaseType.MYSQL
            success = await db_manager.initialize(db_type)
            if not success:
                logger.error("数据库初始化失败")
                return False
            
            # 准备请求参数
            request_data = {
                "data_type": DataTypeEnum(data_type),
                "k_type": k_type,
                "adjust_type": adjust_type,
                "force_update": force  # 修复：直接使用 force 参数
            }
            
            # 处理股票代码
            if stock_codes:
                request_data["stock_codes"] = [code.strip() for code in stock_codes.split(',')]
            
            # 处理日期
            if start_date:
                try:
                    request_data["start_date"] = datetime.strptime(start_date, "%Y-%m-%d").date()
                except ValueError:
                    logger.error("开始日期格式错误，请使用 YYYY-MM-DD 格式")
                    return False
            
            if end_date:
                try:
                    request_data["end_date"] = datetime.strptime(end_date, "%Y-%m-%d").date()
                except ValueError:
                    logger.error("结束日期格式错误，请使用 YYYY-MM-DD 格式")
                    return False
            
            # 创建请求
            request = DataCleaningRequest(**request_data)
            
            # 启动清洗任务
            task_id = await data_cleaning_service.start_cleaning_task(request)
            logger.info(f"数据清洗任务已启动，任务ID: {task_id}")
            
            # 等待任务完成并显示进度
            await monitor_task(task_id)
            
            return True
            
        except Exception as e:
            logger.error(f"执行数据清洗失败: {e}")
            return False
        finally:
            await db_manager.disconnect()
    
    # 运行异步任务
    success = asyncio.run(run_cleaning())
    sys.exit(0 if success else 1)


async def monitor_task(task_id: str):
    """监控任务进度"""
    logger.info("开始监控任务进度...")
    
    while True:
        task_info = await data_cleaning_service.get_task_status(task_id)
        if not task_info:
            logger.error("任务不存在")
            break
        
        # 显示进度
        status_msg = f"状态: {task_info.status.value}, 进度: {task_info.progress:.1f}%"
        if task_info.total_count > 0:
            status_msg += f" ({task_info.processed_count}/{task_info.total_count})"
        if task_info.message:
            status_msg += f", {task_info.message}"
        
        logger.info(status_msg)
        
        # 检查是否完成
        if task_info.status in ["completed", "failed", "cancelled"]:
            if task_info.status == "completed":
                logger.success(f"任务完成！成功: {task_info.success_count}, 失败: {task_info.failed_count}")
            elif task_info.status == "failed":
                logger.error(f"任务失败: {task_info.message}")
                if task_info.error_details:
                    logger.error("错误详情:")
                    for error in task_info.error_details[-5:]:  # 显示最近5个错误
                        logger.error(f"  {error}")
            else:
                logger.warning("任务已取消")
            break
        
        # 等待一段时间再检查
        await asyncio.sleep(2)


@cli.command()
def status():
    """显示服务状态"""
    async def check_status():
        try:
            # 检查数据库连接
            db_type = DatabaseType.MONGODB if settings.database_type.lower() == "mongodb" else DatabaseType.MYSQL
            success = await db_manager.initialize(db_type)
            
            if success:
                logger.success(f"数据库连接正常 ({settings.database_type})")
                
                # 获取统计信息
                total_stocks = await db_manager.count_documents(settings.mongodb_collection_stocks)
                total_market = await db_manager.count_documents(settings.mongodb_collection_market)
                
                logger.info(f"股票基本信息: {total_stocks} 条")
                logger.info(f"股票行情数据: {total_market} 条")
                
                await db_manager.disconnect()
                return True
            else:
                logger.error("数据库连接失败")
                return False
                
        except Exception as e:
            logger.error(f"检查状态失败: {e}")
            return False
    
    success = asyncio.run(check_status())
    sys.exit(0 if success else 1)


@cli.command()
@click.option('--collection', help='集合/表名')
@click.option('--days', default=30, help='删除N天前的数据')
@click.option('--confirm', is_flag=True, help='确认删除')
def cleanup(collection, days, confirm):
    """清理旧数据"""
    if not confirm:
        logger.warning("请使用 --confirm 参数确认删除操作")
        return
    
    async def run_cleanup():
        try:
            # 初始化数据库
            db_type = DatabaseType.MONGODB if settings.database_type.lower() == "mongodb" else DatabaseType.MYSQL
            success = await db_manager.initialize(db_type)
            if not success:
                logger.error("数据库初始化失败")
                return False
            
            # 计算删除日期
            from datetime import timedelta
            cutoff_date = (datetime.now() - timedelta(days=days)).date()
            
            # 删除旧数据
            collections = [collection] if collection else [settings.mongodb_collection_market]
            
            for coll in collections:
                filter_dict = {"trade_date": {"$lt": cutoff_date}}
                deleted_count = await db_manager.delete_many(coll, filter_dict)
                logger.info(f"从 {coll} 删除了 {deleted_count} 条 {days} 天前的数据")
            
            return True
            
        except Exception as e:
            logger.error(f"清理数据失败: {e}")
            return False
        finally:
            await db_manager.disconnect()
    
    success = asyncio.run(run_cleanup())
    sys.exit(0 if success else 1)


@cli.command()
def version():
    """显示版本信息"""
    click.echo(f"AData Stock Cleaning Service V2 - {settings.app_version}")
    click.echo(f"Python: {sys.version}")
    click.echo(f"Database: {settings.database_type}")


if __name__ == '__main__':
    cli()