#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的多线程配置检查
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import current_thread
import multiprocessing

def simple_task(task_id: int):
    """简单的任务"""
    thread_name = current_thread().name
    print(f"任务 {task_id} 在线程 {thread_name} 中执行")
    time.sleep(0.1)  # 模拟一些工作
    return {'task_id': task_id, 'thread_name': thread_name}

def test_basic_multithread():
    """基础多线程测试"""
    print("🔧 系统信息:")
    print(f"   - CPU 核心数: {multiprocessing.cpu_count()}")
    print(f"   - 进程ID: {os.getpid()}")
    
    # 尝试不同的线程数配置
    for workers in [1, 2, 4, 8]:
        print(f"\n🚀 测试 {workers} 个线程:")
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_task = {
                executor.submit(simple_task, i): i 
                for i in range(8)
            }
            
            for future in as_completed(future_to_task):
                result = future.result()
                results.append(result)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # 分析结果
        thread_names = set(result['thread_name'] for result in results)
        print(f"   - 耗时: {duration:.2f} 秒")
        print(f"   - 实际使用线程数: {len(thread_names)}")
        print(f"   - 线程列表: {sorted(thread_names)}")

def check_config():
    """检查配置"""
    print("📋 检查配置文件:")
    
    # 检查 .env 文件
    env_file = ".env"
    if os.path.exists(env_file):
        print(f"   ✅ 找到 {env_file}")
        with open(env_file, 'r') as f:
            lines = f.readlines()
            for line in lines:
                if 'MAX_WORKERS' in line or 'THREAD_BATCH_SIZE' in line:
                    print(f"      {line.strip()}")
    else:
        print(f"   ❌ 未找到 {env_file}")
    
    # 尝试导入配置
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        # 手动设置环境变量（如果 .env 文件存在）
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                for line in f:
                    if '=' in line and not line.strip().startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value
        
        # 直接检查环境变量
        max_workers = os.getenv('MAX_WORKERS', '1')
        thread_batch_size = os.getenv('THREAD_BATCH_SIZE', '10')
        
        print(f"   - MAX_WORKERS: {max_workers}")
        print(f"   - THREAD_BATCH_SIZE: {thread_batch_size}")
        
        return int(max_workers), int(thread_batch_size)
        
    except Exception as e:
        print(f"   ❌ 配置检查失败: {e}")
        return 1, 10

def main():
    """主函数"""
    print("=" * 50)
    print("🔍 多线程配置诊断工具 (简化版)")
    print("=" * 50)
    
    # 1. 检查配置
    max_workers, thread_batch_size = check_config()
    
    # 2. 基础多线程测试
    print(f"\n1️⃣ 基础多线程测试")
    test_basic_multithread()
    
    # 3. 诊断建议
    print(f"\n3️⃣ 诊断建议:")
    cpu_count = multiprocessing.cpu_count()
    
    if max_workers == 1:
        print(f"⚠️  当前配置只使用 1 个线程")
        print(f"   建议: 将 MAX_WORKERS 设置为 {min(cpu_count, 4)}")
    elif max_workers > cpu_count:
        print(f"⚠️  线程数 ({max_workers}) 超过 CPU 核心数 ({cpu_count})")
        print(f"   建议: 将 MAX_WORKERS 设置为 {cpu_count}")
    else:
        print(f"✅ 线程配置合理: {max_workers} 个线程")
    
    print(f"\n📝 推荐配置:")
    print(f"   MAX_WORKERS={min(cpu_count, 4)}")
    print(f"   THREAD_BATCH_SIZE={max(5, min(cpu_count, 4) * 2)}")
    
    print(f"\n💡 解决方案:")
    print(f"   1. 编辑 .env 文件，确保包含:")
    print(f"      MAX_WORKERS=4")
    print(f"      THREAD_BATCH_SIZE=10")
    print(f"   2. 重启应用服务")
    print(f"   3. 使用 python3 test_multithread.py 验证效果")

if __name__ == "__main__":
    main()