#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多线程诊断和优化脚本（简化版）
"""
import os
import asyncio
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import current_thread
import multiprocessing
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from config import settings
    print(f"✅ 成功导入配置")
    print(f"   - MAX_WORKERS: {settings.max_workers}")
    print(f"   - THREAD_BATCH_SIZE: {settings.thread_batch_size}")
except Exception as e:
    print(f"❌ 导入配置失败: {e}")
    sys.exit(1)


def cpu_intensive_task(task_id: int, duration: float = 0.5):
    """
    CPU密集型任务模拟
    """
    thread_name = current_thread().name
    print(f"🔄 任务 {task_id} 开始执行 (线程: {thread_name})")
    
    start_time = time.time()
    
    # 模拟CPU密集型计算
    count = 0
    while time.time() - start_time < duration:
        count += 1
        # 简单的数学计算
        result = sum(i * i for i in range(1000))
    
    end_time = time.time()
    actual_duration = end_time - start_time
    
    print(f"✅ 任务 {task_id} 完成 (线程: {thread_name}, 耗时: {actual_duration:.2f}秒)")
    
    return {
        'task_id': task_id,
        'thread_name': thread_name,
        'duration': actual_duration,
        'count': count
    }


def monitor_cpu_usage():
    """
    简化CPU监控（不依赖psutil）
    """
    try:
        # 尝试读取/proc/loadavg（Linux/macOS）
        with open('/proc/loadavg', 'r') as f:
            load_avg = f.read().split()[:3]
            return {'load_avg': load_avg, 'available': True}
    except:
        return {'load_avg': ['N/A'], 'available': False}


def test_threadpool_execution():
    """
    测试线程池执行效果
    """
    print(f"\n🔧 系统信息:")
    print(f"   - CPU 核心数: {multiprocessing.cpu_count()}")
    print(f"   - 逻辑处理器数: {os.cpu_count()}")
    print(f"   - 当前进程ID: {os.getpid()}")
    
    # 初始CPU信息
    initial_cpu = monitor_cpu_usage()
    if initial_cpu['available']:
        print(f"   - 系统负载: {initial_cpu['load_avg'][0]}")
    else:
        print(f"   - CPU监控: 不可用")
    
    print(f"\n🚀 开始多线程测试...")
    print(f"   - 线程池大小: {settings.max_workers}")
    print(f"   - 任务数量: 20")
    
    start_time = time.time()
    results = []
    
    # 使用线程池执行任务
    with ThreadPoolExecutor(max_workers=settings.max_workers) as executor:
        # 提交所有任务
        future_to_task = {
            executor.submit(cpu_intensive_task, i, 0.5): i 
            for i in range(20)
        }
        
        # 监控执行过程
        completed_count = 0
        for future in as_completed(future_to_task):
            task_id = future_to_task[future]
            try:
                result = future.result()
                results.append(result)
                completed_count += 1
                
                # 每完成5个任务监控一次
                if completed_count % 5 == 0:
                    cpu_info = monitor_cpu_usage()
                    if cpu_info['available']:
                        print(f"📊 完成 {completed_count}/20 任务，负载: {cpu_info['load_avg'][0]}")
                    else:
                        print(f"📊 完成 {completed_count}/20 任务")
                    
            except Exception as e:
                print(f"❌ 任务 {task_id} 失败: {e}")
    
    end_time = time.time()
    total_duration = end_time - start_time
    
    # 分析结果
    print(f"\n📈 执行结果分析:")
    print(f"   - 总耗时: {total_duration:.2f} 秒")
    print(f"   - 平均每任务耗时: {total_duration/20:.2f} 秒")
    
    # 统计使用的线程数
    thread_names = set(result['thread_name'] for result in results)
    print(f"   - 实际使用线程数: {len(thread_names)}")
    print(f"   - 线程列表: {sorted(thread_names)}")
    
    # CPU使用情况
    final_cpu = monitor_cpu_usage()
    if final_cpu['available']:
        print(f"   - 最终系统负载: {final_cpu['load_avg'][0]}")
    
    # 如果只使用了一个线程，提供诊断建议
    if len(thread_names) == 1:
        print(f"\n⚠️  警告: 只使用了一个线程!")
        print_single_thread_diagnosis()
    else:
        print(f"\n✅ 多线程工作正常!")
        
    return results


def print_single_thread_diagnosis():
    """
    单线程问题诊断
    """
    print(f"\n🔍 单线程问题诊断:")
    
    # 检查GIL影响
    print(f"1. Python GIL 影响:")
    print(f"   - Python的GIL会限制CPU密集型任务的并行执行")
    print(f"   - 对于IO密集型任务(如网络请求)，多线程仍然有效")
    
    # 检查配置
    print(f"2. 配置检查:")
    print(f"   - MAX_WORKERS = {settings.max_workers}")
    if settings.max_workers <= 1:
        print(f"   ❌ MAX_WORKERS 设置过小，建议设置为 4-8")
    else:
        print(f"   ✅ MAX_WORKERS 配置正常")
    
    # 系统资源
    print(f"3. 系统资源:")
    print(f"   - 可用CPU核心: {multiprocessing.cpu_count()}")
    
    try:
        import resource
        memory_usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(f"   - 内存使用: {memory_usage} KB")
    except:
        print(f"   - 内存使用: 无法获取")
    
    print(f"\n💡 优化建议:")
    print(f"   1. 对于股票数据获取(IO密集型)，多线程仍然有效")
    print(f"   2. 增加 MAX_WORKERS 到 4-8 个")
    print(f"   3. 调整 THREAD_BATCH_SIZE 到 5-15")
    print(f"   4. 考虑使用 multiprocessing 进行 CPU 密集型任务")


async def test_io_intensive_simulation():
    """
    测试IO密集型任务模拟（更接近实际股票数据获取）
    """
    print(f"\n🌐 IO密集型任务测试...")
    
    def io_intensive_task(task_id: int):
        """模拟IO密集型任务（网络请求）"""
        thread_name = current_thread().name
        print(f"🔄 IO任务 {task_id} 开始 (线程: {thread_name})")
        
        # 模拟网络IO延迟
        time.sleep(0.1)
        
        print(f"✅ IO任务 {task_id} 完成 (线程: {thread_name})")
        return {'task_id': task_id, 'thread_name': thread_name}
    
    start_time = time.time()
    results = []
    
    with ThreadPoolExecutor(max_workers=settings.max_workers) as executor:
        future_to_task = {
            executor.submit(io_intensive_task, i): i 
            for i in range(10)
        }
        
        for future in as_completed(future_to_task):
            result = future.result()
            results.append(result)
    
    end_time = time.time()
    total_duration = end_time - start_time
    
    # 分析IO任务结果
    thread_names = set(result['thread_name'] for result in results)
    print(f"\n📈 IO任务结果:")
    print(f"   - 总耗时: {total_duration:.2f} 秒")
    print(f"   - 使用线程数: {len(thread_names)}")
    print(f"   - 线程列表: {sorted(thread_names)}")
    
    if len(thread_names) > 1:
        print(f"✅ IO密集型多线程工作正常!")
        expected_time = 0.1 * 10  # 如果单线程执行需要的时间
        speedup = expected_time / total_duration
        print(f"   - 理论加速比: {speedup:.2f}x")
    else:
        print(f"❌ IO任务也只使用了单线程，可能存在配置问题")


def main():
    """
    主诊断流程
    """
    print("=" * 60)
    print("📊 多线程处理诊断工具")
    print("=" * 60)
    
    try:
        # 1. 测试CPU密集型任务
        print("\n1️⃣ CPU密集型任务测试")
        cpu_results = test_threadpool_execution()
        
        # 2. 测试IO密集型任务  
        print("\n2️⃣ IO密集型任务测试")
        asyncio.run(test_io_intensive_simulation())
        
        # 3. 配置优化建议
        print("\n3️⃣ 配置优化建议")
        cpu_count = multiprocessing.cpu_count()
        
        if settings.max_workers < cpu_count:
            optimal_workers = min(cpu_count, 8)
            print(f"💡 建议将 MAX_WORKERS 调整为 {optimal_workers}")
            print(f"   当前: {settings.max_workers} → 建议: {optimal_workers}")
        else:
            print(f"✅ MAX_WORKERS 配置合理: {settings.max_workers}")
        
        print(f"\n📝 最终建议配置:")
        print(f"   MAX_WORKERS={min(cpu_count, 8)}")
        print(f"   THREAD_BATCH_SIZE={max(5, settings.max_workers * 2)}")
        
    except Exception as e:
        print(f"❌ 诊断过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()