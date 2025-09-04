#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础功能测试脚本
"""
import sys
import asyncio
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

async def test_imports():
    """测试基本导入"""
    print("=== 测试基本导入 ===")
    
    try:
        from config import settings
        print(f"✓ 配置模块导入成功: {settings.app_name}")
    except ImportError as e:
        print(f"✗ 配置模块导入失败: {e}")
        return False
    
    try:
        from models import DataCleaningRequest, TaskStatusEnum, StockInfo
        print("✓ 数据模型导入成功")
    except ImportError as e:
        print(f"✗ 数据模型导入失败: {e}")
        return False
    
    try:
        from database import MongoDBAdapter
        from mysql_database import MySQLAdapter
        print("✓ 数据库适配器导入成功")
    except ImportError as e:
        print(f"✗ 数据库适配器导入失败: {e}")
        return False
    
    try:
        from database_factory import db_manager, DatabaseType
        print("✓ 数据库工厂导入成功")
    except ImportError as e:
        print(f"✗ 数据库工厂导入失败: {e}")
        return False
    
    try:
        from services import data_cleaning_service
        print("✓ 业务服务导入成功")
    except ImportError as e:
        print(f"✗ 业务服务导入失败: {e}")
        return False
    
    print("所有核心模块导入成功！\n")
    return True

async def test_config():
    """测试配置模块"""
    print("=== 测试配置模块 ===")
    
    from config import settings
    
    print(f"应用名称: {settings.app_name}")
    print(f"应用版本: {settings.app_version}")
    print(f"数据库类型: {settings.database_type}")
    print(f"调试模式: {settings.debug}")
    print(f"服务地址: {settings.host}:{settings.port}")
    print("")

async def test_models():
    """测试数据模型"""
    print("=== 测试数据模型 ===")
    
    from models import StockInfo, DataCleaningRequest, DataTypeEnum
    from datetime import date
    
    # 测试股票信息模型
    try:
        stock = StockInfo(
            stock_code="000001",
            short_name="平安银行",
            exchange="SZ",
            list_date=date(1991, 4, 3)
        )
        print(f"✓ 股票信息模型创建成功: {stock.stock_code} - {stock.short_name}")
    except Exception as e:
        print(f"✗ 股票信息模型创建失败: {e}")
        return False
    
    # 测试请求模型
    try:
        request = DataCleaningRequest(
            data_type=DataTypeEnum.STOCK_INFO,
            force_update=True
        )
        print(f"✓ 清洗请求模型创建成功: {request.data_type}")
    except Exception as e:
        print(f"✗ 清洗请求模型创建失败: {e}")
        return False
    
    print("数据模型测试通过！\n")
    return True

async def test_database_adapters():
    """测试数据库适配器"""
    print("=== 测试数据库适配器 ===")
    
    from database import MongoDBAdapter
    from mysql_database import MySQLAdapter
    from config import settings
    
    # 测试MongoDB适配器创建
    try:
        mongo_adapter = MongoDBAdapter(
            connection_url=settings.mongodb_url,
            database_name=settings.mongodb_database
        )
        print("✓ MongoDB适配器创建成功")
    except Exception as e:
        print(f"✗ MongoDB适配器创建失败: {e}")
        return False
    
    # 测试MySQL适配器创建
    try:
        mysql_adapter = MySQLAdapter(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            database=settings.mysql_database
        )
        print("✓ MySQL适配器创建成功")
    except Exception as e:
        print(f"✗ MySQL适配器创建失败: {e}")
        return False
    
    print("数据库适配器测试通过！\n")
    return True

async def test_services():
    """测试业务服务"""
    print("=== 测试业务服务 ===")
    
    from services import data_cleaning_service, TaskManager, AdataService
    from models import DataCleaningRequest, DataTypeEnum
    
    # 测试任务管理器
    try:
        task_manager = TaskManager()
        request = DataCleaningRequest(data_type=DataTypeEnum.STOCK_INFO)
        task_id = task_manager.create_task(request)
        print(f"✓ 任务管理器测试成功，任务ID: {task_id}")
    except Exception as e:
        print(f"✗ 任务管理器测试失败: {e}")
        return False
    
    # 测试AData服务
    try:
        adata_service = AdataService()
        print("✓ AData服务创建成功")
    except Exception as e:
        print(f"✗ AData服务创建失败: {e}")
        return False
    
    print("业务服务测试通过！\n")
    return True

async def main():
    """主测试函数"""
    print("AData Stock Cleaning Service V2 - 基础功能测试")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_config,
        test_models,
        test_database_adapters,
        test_services,
    ]
    
    all_passed = True
    
    for test in tests:
        try:
            result = await test()
            if not result:
                all_passed = False
        except Exception as e:
            print(f"✗ 测试 {test.__name__} 发生异常: {e}")
            all_passed = False
    
    print("=" * 50)
    if all_passed:
        print("🎉 所有基础功能测试通过！")
        print("\n下一步:")
        print("1. 安装依赖: pip install -r requirements.txt")
        print("2. 配置环境: cp .env.example .env 并编辑配置")
        print("3. 启动服务: python main.py serve")
        return 0
    else:
        print("❌ 部分测试失败，请检查代码")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)