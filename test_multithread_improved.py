#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改进的多线程测试脚本
"""
import asyncio
import sys
import os
import time
from datetime import datetime, timedelta

# 添加项目路径到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from models import DataCleaningRequest, DataTypeEnum
from services import data_cleaning_service
from database_factory import db_manager


async def test_multithread_with_real_stocks():
    """使用真实股票数据测试多线程处理"""
    print("=== 真实股票数据多线程测试 ===")
    
    # 连接数据库
    if not await db_manager.connect():
        print("❌ 数据库连接失败")
        return
    
    print(f"✅ 数据库连接成功 ({settings.database_type})")
    print(f"🔧 多线程配置: MAX_WORKERS={settings.max_workers}, THREAD_BATCH_SIZE={settings.thread_batch_size}")
    
    # 选择少量测试股票（确保更快测试）
    test_stock_codes = [
        "000001",  # 平安银行
        "000002",  # 万科A
        "000858",  # 五粮液
        "600000",  # 浦发银行
        "600036",  # 招商银行
        "000100",  # TCL科技
        "000400",  # 许继电气
        "000500",  # 京城股份
        "600100",  # 同方股份
        "600200"   # 江苏吴中
    ]
    
    # 设置测试日期范围（最近3天）
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=3)
    
    print(f"📅 测试日期范围: {start_date} 到 {end_date}")
    print(f"📊 测试股票: {len(test_stock_codes)} 只")
    print(f"   股票列表: {test_stock_codes}")
    
    # 创建数据清洗请求
    request = DataCleaningRequest(
        data_type=DataTypeEnum.STOCK_MARKET,
        stock_codes=test_stock_codes,
        start_date=start_date,
        end_date=end_date,
        k_type=1,  # 日线
        adjust_type=1,  # 前复权
        force_update=True  # 强制更新，确保有数据处理
    )
    
    print(f"\n🚀 启动多线程数据清洗任务...")
    start_time = datetime.now()
    
    # 启动任务
    task_id = await data_cleaning_service.start_cleaning_task(request)
    print(f"📋 任务ID: {task_id}")
    
    # 监控任务进度
    last_progress = -1
    last_message = ""
    progress_updates = []
    
    while True:
        task_info = await data_cleaning_service.get_task_status(task_id)
        
        if task_info:
            current_time = datetime.now()
            
            # 记录进度变化
            if task_info.progress != last_progress or task_info.message != last_message:
                progress_updates.append({
                    'time': current_time,
                    'progress': task_info.progress,
                    'message': task_info.message,
                    'processed': task_info.processed_count,
                    'total': task_info.total_count
                })
                
                print(f"⏳ {current_time.strftime('%H:%M:%S')} - 进度: {task_info.progress:.1f}% - {task_info.message}")
                last_progress = task_info.progress
                last_message = task_info.message
            
            if task_info.status.value in ['completed', 'failed', 'cancelled']:
                break
        
        await asyncio.sleep(0.5)
    
    end_time = datetime.now()
    duration = end_time - start_time
    
    # 分析进度更新频率
    if len(progress_updates) > 1:
        print(f"\n📈 进度分析:")
        for i, update in enumerate(progress_updates):
            if i == 0:
                continue
            time_diff = (update['time'] - progress_updates[i-1]['time']).total_seconds()
            progress_diff = update['progress'] - progress_updates[i-1]['progress']
            if progress_diff > 0:
                rate = progress_diff / time_diff if time_diff > 0 else 0
                print(f"   更新 {i}: +{progress_diff:.1f}% 在 {time_diff:.1f}秒 (速度: {rate:.1f}%/秒)")
    
    # 显示最终结果
    task_info = await data_cleaning_service.get_task_status(task_id)
    print(f"\n📊 任务完成!")
    print(f"   - 状态: {task_info.status.value}")
    print(f"   - 总耗时: {duration.total_seconds():.2f} 秒")
    print(f"   - 总股票数: {task_info.total_count}")
    print(f"   - 成功数量: {task_info.success_count}")
    print(f"   - 失败数量: {task_info.failed_count}")
    
    if task_info.total_count > 0:
        print(f"   - 平均每股票耗时: {duration.total_seconds() / task_info.total_count:.2f} 秒")
        
        # 估算单线程耗时进行对比
        estimated_single_thread_time = duration.total_seconds() * settings.max_workers
        if settings.max_workers > 1:
            print(f"   - 预估单线程耗时: {estimated_single_thread_time:.2f} 秒")
            print(f"   - 多线程加速比: {estimated_single_thread_time / duration.total_seconds():.2f}x")
    
    if task_info.error_details:
        print(f"\n❌ 错误详情 (最近5个):")
        for error in task_info.error_details[-5:]:
            print(f"   - {error}")
    
    # 断开数据库连接
    await db_manager.disconnect()
    
    return task_info


async def compare_thread_configurations():
    """对比不同线程配置的性能"""
    print("\n" + "="*60)
    print("🔄 多线程配置性能对比测试")
    print("="*60)
    
    # 保存原始配置
    original_max_workers = settings.max_workers
    original_thread_batch_size = settings.thread_batch_size
    
    test_configs = [
        (1, 10),   # 单线程
        (2, 5),    # 2线程
        (4, 10),   # 4线程
        (8, 5),    # 8线程
    ]
    
    results = []
    
    test_stock_codes = ["000001", "000002", "600000", "600036", "000858"]
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=2)
    
    for max_workers, thread_batch_size in test_configs:
        print(f"\n🧪 测试配置: MAX_WORKERS={max_workers}, THREAD_BATCH_SIZE={thread_batch_size}")
        
        # 临时修改配置
        settings.max_workers = max_workers
        settings.thread_batch_size = thread_batch_size
        
        # 连接数据库
        if not await db_manager.connect():
            print("❌ 数据库连接失败")
            continue
        
        request = DataCleaningRequest(
            data_type=DataTypeEnum.STOCK_MARKET,
            stock_codes=test_stock_codes,
            start_date=start_date,
            end_date=end_date,
            force_update=True
        )
        
        start_time = datetime.now()
        task_id = await data_cleaning_service.start_cleaning_task(request)
        
        # 等待任务完成
        while True:
            task_info = await data_cleaning_service.get_task_status(task_id)
            if task_info and task_info.status.value in ['completed', 'failed']:
                break
            await asyncio.sleep(0.5)
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        task_info = await data_cleaning_service.get_task_status(task_id)
        
        result = {
            'max_workers': max_workers,
            'thread_batch_size': thread_batch_size,
            'duration': duration.total_seconds(),
            'success_count': task_info.success_count,
            'failed_count': task_info.failed_count,
            'status': task_info.status.value
        }
        results.append(result)
        
        print(f"   ⏱️ 耗时: {duration.total_seconds():.2f} 秒")
        print(f"   ✅ 成功: {task_info.success_count}")
        print(f"   ❌ 失败: {task_info.failed_count}")
        
        await db_manager.disconnect()
    
    # 恢复原始配置
    settings.max_workers = original_max_workers
    settings.thread_batch_size = original_thread_batch_size
    
    # 分析结果
    print(f"\n📊 性能对比结果:")
    print(f"{'配置':<20} {'耗时(秒)':<10} {'成功数':<8} {'加速比':<8}")
    print("-" * 50)
    
    baseline_time = results[0]['duration'] if results else 0
    
    for result in results:
        speedup = baseline_time / result['duration'] if result['duration'] > 0 else 0
        config_str = f"{result['max_workers']}线程/{result['thread_batch_size']}批次"
        print(f"{config_str:<20} {result['duration']:<10.2f} {result['success_count']:<8} {speedup:<8.2f}")
    
    # 推荐配置
    if len(results) > 1:
        best_result = min(results[1:], key=lambda x: x['duration'])
        print(f"\n💡 最佳配置推荐:")
        print(f"   MAX_WORKERS={best_result['max_workers']}")
        print(f"   THREAD_BATCH_SIZE={best_result['thread_batch_size']}")
        print(f"   加速比: {baseline_time / best_result['duration']:.2f}x")


async def main():
    """主测试函数"""
    print("🔍 多线程股票数据处理测试")
    print("=" * 50)
    
    try:
        # 1. 基础多线程测试
        task_info = await test_multithread_with_real_stocks()
        
        # 2. 如果基础测试成功，进行配置对比
        if task_info and task_info.status.value == 'completed':
            await compare_thread_configurations()
        else:
            print("\n⚠️ 基础测试未成功完成，跳过配置对比测试")
        
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())