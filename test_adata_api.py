#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试adata API接口
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

def test_adata_api():
    """测试adata API接口"""
    try:
        import adata
        
        print("🔍 测试adata API接口")
        print("=" * 60)
        
        # 检查adata版本和属性
        print(f"📦 adata版本: {getattr(adata, '__version__', 'Unknown')}")
        print(f"📋 adata模块属性: {dir(adata)}")
        
        # 检查stock模块
        if hasattr(adata, 'stock'):
            print(f"📋 stock模块属性: {dir(adata.stock)}")
            
            # 检查info模块
            if hasattr(adata.stock, 'info'):
                print(f"📋 stock.info模块属性: {dir(adata.stock.info)}")
                
                # 尝试不同的股票列表获取方法
                methods_to_try = [
                    'get_stock_list',
                    'all_stock',
                    'stock_list',
                    'get_all_stock',
                    'list_stock'
                ]
                
                for method in methods_to_try:
                    if hasattr(adata.stock.info, method):
                        print(f"✅ 找到方法: adata.stock.info.{method}")
                        try:
                            result = getattr(adata.stock.info, method)()
                            print(f"   📊 结果类型: {type(result)}")
                            if hasattr(result, '__len__'):
                                print(f"   📊 结果长度: {len(result)}")
                            if hasattr(result, 'head'):
                                print(f"   📊 前5行: {result.head()}")
                        except Exception as e:
                            print(f"   ❌ 调用失败: {e}")
            
            # 检查market模块
            if hasattr(adata.stock, 'market'):
                print(f"📋 stock.market模块属性: {dir(adata.stock.market)}")
                
                # 尝试不同的行情数据获取方法
                market_methods = [
                    'get_market',
                    'market_data', 
                    'daily',
                    'get_daily',
                    'get_stock_market'
                ]
                
                for method in market_methods:
                    if hasattr(adata.stock.market, method):
                        print(f"✅ 找到方法: adata.stock.market.{method}")
        
        # 尝试直接调用一些常见方法
        print(f"\n🧪 尝试常见方法...")
        
        common_methods = [
            'stock_list',
            'get_stock_list', 
            'all_stock',
            'market_data',
            'daily_market',
            'get_market_data'
        ]
        
        for method in common_methods:
            if hasattr(adata, method):
                print(f"✅ 找到顶级方法: adata.{method}")
                
        # 检查代理设置
        print(f"\n🔧 尝试设置代理...")
        adata.proxy(is_proxy=False)
        print("✅ 代理设置完成")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

def test_manual_api():
    """手动测试API调用"""
    try:
        import adata
        
        print(f"\n🧪 手动测试API调用")
        print("=" * 60)
        
        # 初始化
        adata.proxy(is_proxy=False)
        
        # 尝试不同的API调用方式
        api_attempts = [
            # 方式1: 使用stock_list函数
            lambda: adata.stock_list(),
            # 方式2: 使用get_stock_list函数  
            lambda: adata.get_stock_list(),
            # 方式3: 通过stock.info模块
            lambda: adata.stock.info.get_stock_list(),
            # 方式4: 通过stock.info模块的其他方法
            lambda: adata.stock.info.all_stock(),
        ]
        
        for i, attempt in enumerate(api_attempts, 1):
            try:
                print(f"📞 尝试方式{i}...")
                result = attempt()
                print(f"✅ 成功! 类型: {type(result)}, 长度: {len(result) if hasattr(result, '__len__') else 'N/A'}")
                if hasattr(result, 'head'):
                    print(f"📊 前3行数据:")
                    print(result.head(3))
                break
            except Exception as e:
                print(f"❌ 方式{i}失败: {e}")
        
    except Exception as e:
        print(f"❌ 手动测试失败: {e}")

if __name__ == "__main__":
    test_adata_api()
    test_manual_api()