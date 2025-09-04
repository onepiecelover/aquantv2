#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试项目的AdataService
"""
import sys
import os
import asyncio

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

async def test_adata_service():
    """测试项目的AdataService"""
    try:
        from services import AdataService
        
        print("🧪 测试项目的AdataService")
        print("=" * 60)
        
        # 创建服务实例
        service = AdataService()
        
        # 1. 测试获取股票列表
        print(f"\n📋 测试获取股票列表...")
        try:
            stock_list = await service.get_all_stock_codes()
            print(f"✅ 获取到 {len(stock_list)} 只股票")
            print(f"📊 数据列: {list(stock_list.columns)}")
            print(f"📊 前5只股票:")
            print(stock_list.head())
            
            if not stock_list.empty:
                # 获取第一只股票代码
                test_stock = stock_list.iloc[0]['stock_code']
                print(f"🎯 将使用股票 {test_stock} 进行市场数据测试")
                
                # 2. 测试获取市场数据
                print(f"\n📈 测试获取股票 {test_stock} 的市场数据...")
                try:
                    market_data = await service.get_stock_market_data(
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
                        market_data = await service.get_stock_market_data(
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
                            market_data = await service.get_stock_market_data(
                                stock_code=test_stock,
                                start_date="2024-01-01",
                                k_type=1,
                                adjust_type=1
                            )
                            
                            if market_data.empty:
                                print("❌ 所有尝试都获取不到市场数据")
                                print("🔍 问题分析:")
                                print("  1. adata数据源可能暂时不可用")
                                print("  2. 需要代理访问")
                                print("  3. API参数格式问题")
                                print("  4. 网络连接问题")
                        
                    if not market_data.empty:
                        print(f"✅ 获取到 {len(market_data)} 条市场数据")
                        print(f"📊 数据列: {list(market_data.columns)}")
                        print(f"📅 日期范围: {market_data['trade_date'].min()} 到 {market_data['trade_date'].max()}")
                        print(f"📊 最近5条数据:")
                        print(market_data.head())
                    
                except Exception as e:
                    print(f"❌ 获取市场数据失败: {e}")
                    import traceback
                    traceback.print_exc()
                
        except Exception as e:
            print(f"❌ 获取股票列表失败: {e}")
            import traceback
            traceback.print_exc()
            
        # 3. 测试具体的API调用问题
        print(f"\n🔍 检查adata API状态...")
        try:
            import adata
            
            # 检查代理设置
            print(f"📡 当前代理设置:")
            from config import settings
            print(f"   ADATA_PROXY: {settings.adata_proxy}")
            print(f"   ADATA_PROXY_IP: {settings.adata_proxy_ip}")
            print(f"   ADATA_PROXY_URL: {settings.adata_proxy_url}")
            
            # 直接测试API
            print(f"\n🧪 直接测试adata API...")
            adata.proxy(is_proxy=False)  # 确保不使用代理
            
            # 测试股票列表
            stock_list_direct = adata.stock.info.all_code()
            print(f"✅ 直接API获取到 {len(stock_list_direct)} 只股票")
            
            # 测试市场数据
            if not stock_list_direct.empty:
                test_code = stock_list_direct.iloc[0]['stock_code']
                print(f"🎯 直接测试股票 {test_code} 的市场数据...")
                
                market_direct = adata.stock.market.get_market(
                    test_code, "2024-08-01", "2024-08-31", 1, 1
                )
                
                if market_direct.empty:
                    print("❌ 直接API也获取不到市场数据")
                    print("💡 这确认了adata数据源的问题")
                else:
                    print(f"✅ 直接API获取到 {len(market_direct)} 条数据")
                    
        except Exception as e:
            print(f"❌ 直接API测试失败: {e}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_adata_service())