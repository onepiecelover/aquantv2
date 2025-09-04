#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试正确的adata API调用
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

def test_correct_adata_api():
    """测试正确的adata API调用"""
    try:
        import adata
        
        print("🧪 测试正确的adata API调用")
        print("=" * 60)
        
        # 初始化
        adata.proxy(is_proxy=False)
        print("✅ 代理设置完成")
        
        # 1. 测试获取股票列表
        print(f"\n📋 获取股票列表...")
        try:
            stock_list = adata.stock.info.all_code()
            print(f"✅ 获取到 {len(stock_list)} 只股票")
            print(f"📊 数据列: {list(stock_list.columns)}")
            print(f"📊 前5只股票:")
            print(stock_list.head())
            
            # 获取第一只股票代码用于测试
            if not stock_list.empty:
                test_stock = stock_list.iloc[0]['code']
                print(f"🎯 将使用股票 {test_stock} 进行市场数据测试")
                
                # 2. 测试获取市场数据
                print(f"\n📈 获取股票 {test_stock} 的市场数据...")
                try:
                    # 测试最近1个月的数据
                    market_data = adata.stock.market.get_market(
                        stock_code=test_stock,
                        start_date="2024-08-01",
                        end_date="2024-08-31",
                        k_type=1,
                        adjust_type=1
                    )
                    
                    if market_data.empty:
                        print("❌ 市场数据为空")
                        
                        # 尝试更早的日期
                        print("🔄 尝试更早的日期范围...")
                        market_data = adata.stock.market.get_market(
                            stock_code=test_stock,
                            start_date="2024-01-01",
                            end_date="2024-01-31",
                            k_type=1,
                            adjust_type=1
                        )
                        
                        if market_data.empty:
                            print("❌ 更早日期的数据也为空")
                            
                            # 尝试不指定结束日期
                            print("🔄 尝试不指定结束日期...")
                            market_data = adata.stock.market.get_market(
                                stock_code=test_stock,
                                start_date="2024-01-01",
                                k_type=1,
                                adjust_type=1
                            )
                        
                    if not market_data.empty:
                        print(f"✅ 获取到 {len(market_data)} 条市场数据")
                        print(f"📊 数据列: {list(market_data.columns)}")
                        print(f"📅 日期范围: {market_data['trade_date'].min()} 到 {market_data['trade_date'].max()}")
                        print(f"📊 最近5条数据:")
                        print(market_data.head())
                    else:
                        print("❌ 所有尝试都获取不到市场数据")
                    
                except Exception as e:
                    print(f"❌ 获取市场数据失败: {e}")
                    import traceback
                    traceback.print_exc()
                
        except Exception as e:
            print(f"❌ 获取股票列表失败: {e}")
            import traceback
            traceback.print_exc()
        
        # 3. 测试几个具体的股票代码
        print(f"\n🎯 测试具体的股票代码...")
        
        test_stocks = ["000001", "000002", "600000", "600036"]
        
        for stock_code in test_stocks:
            print(f"\n📈 测试股票 {stock_code}...")
            try:
                data = adata.stock.market.get_market(
                    stock_code=stock_code,
                    start_date="2024-08-01",
                    end_date="2024-08-31",
                    k_type=1,
                    adjust_type=1
                )
                
                if data.empty:
                    print(f"   ❌ 无数据")
                else:
                    print(f"   ✅ 获取到 {len(data)} 条数据")
                    print(f"   📅 日期范围: {data['trade_date'].min()} 到 {data['trade_date'].max()}")
                    
            except Exception as e:
                print(f"   ❌ 获取失败: {e}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_correct_adata_api()