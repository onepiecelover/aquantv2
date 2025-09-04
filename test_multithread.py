#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多线程处理测试脚本
"""
import asyncio
import sys
import os
from datetime import datetime, timedelta

# 添加项目路径到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from models import DataCleaningRequest, DataTypeEnum
from services import data_cleaning_service
from database_factory import db_manager


async def test_multithread_processing():
    """测试多线程处理功能"""
    print("=== 多线程股票数据清洗测试 ===")
    
    # 连接数据库
    if not await db_manager.connect():
        print("❌ 数据库连接失败")
        return
    
    print(f"✅ 数据库连接成功 ({settings.database_type})")
    
    # 配置多线程参数
    print(f"🔧 多线程配置:")
    print(f"   - 最大工作线程数: {settings.max_workers}")
    print(f"   - 线程批次大小: {settings.thread_batch_size}")
    
    # 测试股票代码列表（少量股票用于测试）
    test_stock_codes = [
        "000001",  # 平安银行
        "000002",  # 万科A
        "000858",  # 五粮液
        "600000",  # 浦发银行
        "600036"   # 招商银行
    ]
    
    # 设置测试日期范围（最近7天）
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=7)
    
    print(f"📅 测试日期范围: {start_date} 到 {end_date}")
    print(f"📊 测试股票: {test_stock_codes}")
    
    # 创建数据清洗请求
    request = DataCleaningRequest(
        data_type=DataTypeEnum.STOCK_MARKET,
        stock_codes=test_stock_codes,
        start_date=start_date,
        end_date=end_date,
        k_type=1,  # 日线
        adjust_type=1,  # 前复权
        force_update=False  # 跳过已存在数据
    )
    
    print("\n🚀 启动多线程数据清洗任务...")
    start_time = datetime.now()
    
    # 启动任务
    task_id = await data_cleaning_service.start_cleaning_task(request)
    print(f"📋 任务ID: {task_id}")
    
    # 监控任务进度
    last_progress = -1
    while True:
        task_info = await data_cleaning_service.get_task_status(task_id)
        
        if task_info:
            if task_info.progress != last_progress:
                print(f"⏳ 进度: {task_info.progress:.1f}% - {task_info.message}")
                last_progress = task_info.progress
            
            if task_info.status.value in ['completed', 'failed', 'cancelled']:
                break
        
        await asyncio.sleep(1)
    
    end_time = datetime.now()
    duration = end_time - start_time
    
    # 显示最终结果
    task_info = await data_cleaning_service.get_task_status(task_id)
    print(f"\n📈 任务完成!")
    print(f"   - 状态: {task_info.status.value}")
    print(f"   - 耗时: {duration.total_seconds():.2f} 秒")
    print(f"   - 总数量: {task_info.total_count}")
    print(f"   - 成功数量: {task_info.success_count}")
    print(f"   - 失败数量: {task_info.failed_count}")
    print(f"   - 处理速度: {task_info.total_count / duration.total_seconds():.2f} 股票/秒")
    
    if task_info.error_details:
        print(f"❌ 错误详情:")
        for error in task_info.error_details[-5:]:  # 显示最近5个错误
            print(f"   - {error}")
    
    # 断开数据库连接
    await db_manager.disconnect()
    print("✅ 测试完成")


async def compare_single_vs_multithread():
    """对比单线程和多线程性能"""
    print("=== 单线程 vs 多线程性能对比 ===")
    
    # 连接数据库
    if not await db_manager.connect():
        print("❌ 数据库连接失败")
        return
    
    test_stock_codes = [
        "000001", "000002", "000858", "600000", "600036",
        "000100", "000400", "000500", "600100", "600200"
    ]
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=3)
    
    print(f"📊 测试股票数量: {len(test_stock_codes)}")
    print(f"📅 测试日期范围: {start_date} 到 {end_date}")
    
    # 测试单线程
    print("\n🔄 测试单线程处理...")
    settings.max_workers = 1  # 强制使用单线程
    
    request_single = DataCleaningRequest(
        data_type=DataTypeEnum.STOCK_MARKET,
        stock_codes=test_stock_codes,
        start_date=start_date,
        end_date=end_date,
        force_update=True  # 强制更新，避免跳过影响时间测量
    )
    
    start_time = datetime.now()
    task_id_single = await data_cleaning_service.start_cleaning_task(request_single)
    
    # 等待单线程任务完成
    while True:
        task_info = await data_cleaning_service.get_task_status(task_id_single)
        if task_info and task_info.status.value in ['completed', 'failed']:
            break
        await asyncio.sleep(0.5)
    
    single_duration = datetime.now() - start_time
    print(f"   ⏱️ 单线程耗时: {single_duration.total_seconds():.2f} 秒")
    
    # 测试多线程
    print("\n🚀 测试多线程处理...")
    settings.max_workers = 4  # 使用4个线程
    
    request_multi = DataCleaningRequest(
        data_type=DataTypeEnum.STOCK_MARKET,
        stock_codes=test_stock_codes,
        start_date=start_date,
        end_date=end_date,
        force_update=True  # 强制更新
    )
    
    start_time = datetime.now()
    task_id_multi = await data_cleaning_service.start_cleaning_task(request_multi)
    
    # 等待多线程任务完成
    while True:
        task_info = await data_cleaning_service.get_task_status(task_id_multi)
        if task_info and task_info.status.value in ['completed', 'failed']:
            break
        await asyncio.sleep(0.5)
    
    multi_duration = datetime.now() - start_time
    print(f"   ⏱️ 多线程耗时: {multi_duration.total_seconds():.2f} 秒")
    
    # 性能对比
    if single_duration.total_seconds() > 0:
        speedup = single_duration.total_seconds() / multi_duration.total_seconds()
        print(f"\n📊 性能对比:")
        print(f"   - 加速比: {speedup:.2f}x")
        print(f"   - 效率提升: {(speedup - 1) * 100:.1f}%")
    
    await db_manager.disconnect()
    print("✅ 对比测试完成")


async def main():
    """主函数"""
    print("股票数据清洗多线程处理测试\n")
    
    try:
        # 基础多线程测试
        await test_multithread_processing()
        
        print("\n" + "="*50 + "\n")
        
        # 性能对比测试
        await compare_single_vs_multithread()
        
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())