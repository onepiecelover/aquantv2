#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试MySQL数据插入问题"""
import asyncio
import sys
import os
from datetime import datetime, date

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

async def test_mysql_insert():
    """测试MySQL数据插入功能"""
    try:
        from config import settings
        from database_factory import db_manager, DatabaseType
        
        print("🔍 测试MySQL数据插入功能")
        print("=" * 60)
        print(f"📊 当前配置:")
        print(f"   - DATABASE_TYPE: {settings.database_type}")
        print(f"   - MYSQL_HOST: {settings.mysql_host}")
        print(f"   - MYSQL_DATABASE: {settings.mysql_database}")
        print(f"   - MYSQL_USER: {settings.mysql_user}")
        
        # 初始化数据库连接
        print(f"\n🔧 初始化数据库连接...")
        await db_manager.initialize(DatabaseType.MYSQL)
        
        # 检查连接状态
        if await db_manager.is_connected():
            print("✅ 数据库连接成功")
        else:
            print("❌ 数据库连接失败")
            return
        
        # 测试数据
        test_data = {
            "stock_code": "000001",
            "trade_date": date(2024, 1, 1),
            "open": 10.50,      # API字段名
            "high": 11.20,
            "low": 10.30,
            "close": 11.00,
            "change": 0.50,
            "volume": 1000000,
            "amount": 10500000.0,
            "change_pct": 4.76,
            "turnover_rate": 0.25,
            "pre_close": 10.00,
            "k_type": 1,
            "adjust_type": 1
        }
        
        print(f"\n📤 测试插入数据:")
        print(f"   - stock_code: {test_data['stock_code']}")
        print(f"   - trade_date: {test_data['trade_date']}")
        print(f"   - open: {test_data['open']} (应该映射为 open_price)")
        print(f"   - close: {test_data['close']} (应该映射为 close_price)")
        
        # 单条插入测试
        print(f"\n🧪 测试1: 单条插入 (insert_one)")
        try:
            result = await db_manager.insert_one("stock_market", test_data)
            if result:
                print("✅ 单条插入成功")
            else:
                print("❌ 单条插入失败")
        except Exception as e:
            print(f"❌ 单条插入异常: {e}")
            import traceback
            traceback.print_exc()
        
        # 检查数据是否真的插入了
        print(f"\n🔍 检查数据是否插入...")
        try:
            count = await db_manager.count_documents("stock_market", {})
            print(f"📊 当前数据库记录数: {count}")
            
            if count > 0:
                # 查询刚插入的数据
                records = await db_manager.find_many("stock_market", 
                                                   {"stock_code": "000001"}, 
                                                   limit=1)
                if records:
                    print(f"✅ 找到插入的数据:")
                    record = records[0]
                    for key, value in record.items():
                        print(f"   - {key}: {value}")
                else:
                    print("❌ 未找到插入的数据")
            else:
                print("❌ 数据库中没有任何记录")
                
        except Exception as e:
            print(f"❌ 查询数据异常: {e}")
            import traceback
            traceback.print_exc()
        
        # 清理测试数据
        print(f"\n🧹 清理测试数据...")
        try:
            await db_manager.delete_many("stock_market", {"stock_code": "000001"})
            print("✅ 测试数据已清理")
        except Exception as e:
            print(f"⚠️ 清理数据失败: {e}")
        
    except ImportError as e:
        print(f"❌ 导入模块失败: {e}")
    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

async def test_field_mapping():
    """测试字段映射功能"""
    try:
        from mysql_database import MySQLAdapter
        
        print(f"🧪 测试字段映射功能")
        print("=" * 40)
        
        # 创建适配器实例进行测试
        adapter = MySQLAdapter("localhost", 3306, "root", "angle123", "adata_stocks_v2")
        
        # 测试API字段到数据库字段的映射
        api_data = {
            "open": 10.50,
            "high": 11.20,
            "low": 10.30,
            "close": 11.00,
            "change": 0.50,
            "stock_code": "000001",
            "volume": 1000000
        }
        
        print(f"原始API数据: {api_data}")
        
        converted_data = adapter._convert_api_fields_to_db_fields(api_data)
        print(f"转换后DB数据: {converted_data}")
        
        # 验证字段映射
        expected_mappings = {
            "open": "open_price",
            "high": "high_price", 
            "low": "low_price",
            "close": "close_price",
            "change": "change_amount"
        }
        
        print(f"\n✅ 字段映射检查:")
        for api_field, db_field in expected_mappings.items():
            if api_field in api_data:
                if db_field in converted_data and converted_data[db_field] == api_data[api_field]:
                    print(f"   ✓ {api_field} -> {db_field}: {api_data[api_field]}")
                else:
                    print(f"   ✗ {api_field} -> {db_field}: 映射失败")
        
        # 检查未映射字段是否保持不变
        for key, value in api_data.items():
            if key not in expected_mappings:
                if key in converted_data and converted_data[key] == value:
                    print(f"   ✓ {key}: {value} (保持不变)")
                else:
                    print(f"   ✗ {key}: 字段丢失")
                    
    except Exception as e:
        print(f"❌ 字段映射测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_field_mapping())
    print()
    asyncio.run(test_mysql_insert())