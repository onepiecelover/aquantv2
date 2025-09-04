#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试单只股票数据获取
"""
import sys
import os
from datetime import datetime, date

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

def test_single_stock_data():
    """测试单只股票数据获取"""
    try:
        import adata
        
        print("🧪 测试单只股票数据获取")
        print("=" * 60)
        
        # 初始化adata
        adata.proxy(is_proxy=False)
        
        # 测试不同的参数组合
        test_cases = [
            {
                "desc": "测试000001，从2024年开始",
                "stock_code": "000001",
                "start_date": "2024-01-01",
                "end_date": None,
                "k_type": 1,
                "adjust_type": 1
            },
            {
                "desc": "测试000001，从2023年开始",
                "stock_code": "000001",
                "start_date": "2023-01-01",
                "end_date": None,
                "k_type": 1,
                "adjust_type": 1
            },
            {
                "desc": "测试000001，最近30天",
                "stock_code": "000001",
                "start_date": "2024-08-01",
                "end_date": "2024-08-31",
                "k_type": 1,
                "adjust_type": 1
            },
            {
                "desc": "测试SZ000001格式",
                "stock_code": "sz000001",
                "start_date": "2024-01-01",
                "end_date": None,
                "k_type": 1,
                "adjust_type": 1
            },
            {
                "desc": "测试600000上海股票",
                "stock_code": "600000",
                "start_date": "2024-01-01",
                "end_date": None,
                "k_type": 1,
                "adjust_type": 1
            }
        ]
        
        for i, case in enumerate(test_cases, 1):
            print(f"\n📊 测试{i}: {case['desc']}")
            print(f"   参数: {case['stock_code']}, {case['start_date']}, {case['end_date']}")
            
            try:
                df = adata.stock.market.get_market(
                    case['stock_code'], case['start_date'], case['end_date'], 
                    case['k_type'], case['adjust_type']
                )
                
                if df.empty:
                    print(f"   ❌ 数据为空")
                else:
                    print(f"   ✅ 获取到 {len(df)} 条数据")
                    print(f"   📅 日期范围: {df['trade_date'].min()} 到 {df['trade_date'].max()}")
                    break  # 找到有数据的就停止
                    
            except Exception as e:
                print(f"   ❌ 获取失败: {e}")
        
        # 测试其他API
        print(f"\n" + "="*60)
        print("🔍 测试其他adata API...")
        
        try:
            # 测试股票列表获取
            stock_list = adata.stock.info.get_stock_list()
            print(f"✅ 股票列表: 获取到 {len(stock_list)} 只股票")
            if not stock_list.empty:
                print(f"   前5只股票: {list(stock_list.head()['stock_code'])}")
                
                # 用获取到的股票代码测试
                test_code = stock_list.iloc[0]['stock_code']
                print(f"\n📊 用真实股票代码测试: {test_code}")
                df_real = adata.stock.market.get_market(
                    test_code, "2024-08-01", "2024-08-31", 1, 1
                )
                if df_real.empty:
                    print(f"   ❌ 仍然为空")
                else:
                    print(f"   ✅ 获取到 {len(df_real)} 条数据")
                    print(f"   📅 日期范围: {df_real['trade_date'].min()} 到 {df_real['trade_date'].max()}")
                    
        except Exception as e:
            print(f"❌ 测试其他API失败: {e}")
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_single_stock_data()