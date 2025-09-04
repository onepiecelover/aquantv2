#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的多线程验证脚本（无外部依赖）
"""
import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import current_thread
import multiprocessing


def simulate_stock_processing(stock_code: str, duration: float = 0.2):
    """
    模拟股票数据处理
    """
    thread_name = current_thread().name
    start_time = time.time()
    
    print(f"🔄 [{thread_name}] 开始处理股票 {stock_code}")
    
    # 模拟网络IO延迟（股票数据获取）
    time.sleep(duration)
    
    # 模拟一些CPU计算
    result = sum(i * i for i in range(1000))
    
    end_time = time.time()
    actual_duration = end_time - start_time
    
    print(f"✅ [{thread_name}] 完成股票 {stock_code}，耗时 {actual_duration:.2f}秒")
    
    return {
        'stock_code': stock_code,
        'thread_name': thread_name,
        'duration': actual_duration,
        'result': result
    }


def test_multithread_processing():
    """
    测试多线程股票处理
    """
    print("🔧 系统信息:")
    print(f"   - CPU 核心数: {multiprocessing.cpu_count()}")
    print(f"   - 进程ID: {os.getpid()}")
    
    # 模拟股票代码
    stock_codes = [
        "000001", "000002", "000858", "600000", "600036",
        "000100", "000400", "000500", "600100", "600200",
        "300001", "300002", "300003", "300004", "300005"
    ]
    
    # 测试不同的线程配置
    test_configs = [
        {'max_workers': 1, 'name': '单线程'},
        {'max_workers': 2, 'name': '2线程'},
        {'max_workers': 4, 'name': '4线程'},
        {'max_workers': 8, 'name': '8线程'},
    ]
    
    results = []
    
    for config in test_configs:
        max_workers = config['max_workers']
        config_name = config['name']
        
        print(f"\n🚀 测试 {config_name} (max_workers={max_workers})")
        
        start_time = time.time()
        thread_stats = {}
        results_list = []
        
        with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="StockWorker") as executor:
            # 提交所有任务
            future_to_stock = {
                executor.submit(simulate_stock_processing, stock_code, 0.1): stock_code
                for stock_code in stock_codes
            }
            
            # 收集结果
            for future in as_completed(future_to_stock):
                stock_code = future_to_stock[future]
                try:
                    result = future.result()
                    results_list.append(result)
                    
                    # 统计线程使用情况
                    thread_name = result['thread_name']
                    if thread_name not in thread_stats:
                        thread_stats[thread_name] = 0
                    thread_stats[thread_name] += 1
                    
                except Exception as e:
                    print(f"❌ 股票 {stock_code} 处理失败: {e}")
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 分析结果
        actual_threads_used = len(thread_stats)
        avg_per_stock = total_duration / len(stock_codes) if stock_codes else 0
        
        print(f"   📊 结果:")
        print(f"      - 总耗时: {total_duration:.2f} 秒")
        print(f"      - 实际使用线程数: {actual_threads_used}")
        print(f"      - 平均每股票耗时: {avg_per_stock:.2f} 秒")
        print(f"      - 线程使用统计: {dict(thread_stats)}")
        
        # 检查是否真正使用了多线程
        if max_workers > 1 and actual_threads_used == 1:
            print(f"      ⚠️ 警告: 配置了 {max_workers} 个线程，但只使用了 1 个")
        elif max_workers > 1 and actual_threads_used > 1:
            print(f"      ✅ 多线程工作正常!")
        
        results.append({
            'config': config_name,
            'max_workers': max_workers,
            'total_duration': total_duration,
            'actual_threads': actual_threads_used,
            'avg_per_stock': avg_per_stock
        })
    
    # 性能对比分析
    print(f"\n📈 性能对比:")
    print(f"{'配置':<10} {'线程数':<8} {'耗时(秒)':<10} {'实际线程':<10} {'加速比':<8}")
    print("-" * 55)
    
    baseline_time = results[0]['total_duration'] if results else 1
    
    for result in results:
        speedup = baseline_time / result['total_duration'] if result['total_duration'] > 0 else 0
        print(f"{result['config']:<10} {result['max_workers']:<8} {result['total_duration']:<10.2f} {result['actual_threads']:<10} {speedup:<8.2f}")
    
    return results


def diagnose_thread_issues():
    """
    诊断多线程问题
    """
    print(f"\n🔍 多线程问题诊断:")
    
    cpu_count = multiprocessing.cpu_count()
    print(f"1. 系统信息:")
    print(f"   - CPU 核心数: {cpu_count}")
    print(f"   - Python 版本: {os.sys.version}")
    
    print(f"2. GIL 影响分析:")
    print(f"   - Python 的 GIL 会限制 CPU 密集型任务的并行")
    print(f"   - IO 密集型任务（如网络请求）可以有效并行")
    print(f"   - 股票数据获取主要是 IO 密集型，应该能够并行")
    
    print(f"3. 建议优化:")
    print(f"   - 对于 IO 密集型任务，设置线程数为 CPU 核心数的 1-2 倍")
    print(f"   - 推荐配置: MAX_WORKERS = {min(cpu_count * 2, 8)}")
    print(f"   - 批次大小: THREAD_BATCH_SIZE = {max(5, cpu_count)}")
    
    # 检查环境变量
    print(f"4. 环境变量检查:")
    max_workers = os.getenv('MAX_WORKERS', 'None')
    thread_batch_size = os.getenv('THREAD_BATCH_SIZE', 'None')
    print(f"   - MAX_WORKERS: {max_workers}")
    print(f"   - THREAD_BATCH_SIZE: {thread_batch_size}")
    
    if max_workers == 'None':
        print(f"   ⚠️ 未设置 MAX_WORKERS 环境变量")
    elif int(max_workers) <= 1:
        print(f"   ⚠️ MAX_WORKERS 设置过小: {max_workers}")
    else:
        print(f"   ✅ MAX_WORKERS 配置正常: {max_workers}")


def main():
    """
    主测试函数
    """
    print("=" * 60)
    print("🧪 多线程处理能力验证测试")
    print("=" * 60)
    
    try:
        # 1. 多线程处理测试
        results = test_multithread_processing()
        
        # 2. 问题诊断
        diagnose_thread_issues()
        
        # 3. 结论和建议
        print(f"\n💡 测试结论:")
        
        # 检查是否有效使用了多线程
        single_thread_time = results[0]['total_duration'] if results else 0
        best_multithread = max(results[1:], key=lambda x: x['actual_threads']) if len(results) > 1 else None
        
        if best_multithread and best_multithread['actual_threads'] > 1:
            speedup = single_thread_time / best_multithread['total_duration']
            print(f"   ✅ 多线程功能正常工作")
            print(f"   📈 最佳配置: {best_multithread['config']}")
            print(f"   🚀 加速比: {speedup:.2f}x")
            
            if speedup < 1.5:
                print(f"   ⚠️ 加速效果有限，可能原因:")
                print(f"      - 网络IO是瓶颈")
                print(f"      - 数据源限制了并发访问")
                print(f"      - 任务太简单，线程开销相对较大")
        else:
            print(f"   ❌ 多线程未能正常工作")
            print(f"   🔧 请检查:")
            print(f"      - Python 版本是否支持多线程")
            print(f"      - 是否有阻塞操作")
            print(f"      - 线程池配置是否正确")
        
        print(f"\n📝 针对股票数据处理的建议:")
        print(f"   1. 使用 4-8 个线程处理股票数据")
        print(f"   2. 设置适当的批次大小避免内存问题")
        print(f"   3. 添加请求延迟避免被数据源限流")
        print(f"   4. 监控线程使用情况和错误率")
        
    except KeyboardInterrupt:
        print(f"\n⏹️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()