#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 --force 参数的处理逻辑（简化版）
"""

def test_force_parameter_logic():
    """测试 force 参数逻辑"""
    print("🔍 测试 force 参数逻辑...")
    
    # 模拟命令行参数的不同组合
    test_cases = [
        {"name": "默认参数", "force": False, "skip_existing": True},
        {"name": "--force", "force": True, "skip_existing": True},
        {"name": "--force --no-skip-existing", "force": True, "skip_existing": False},
        {"name": "--no-skip-existing", "force": False, "skip_existing": False},
    ]
    
    print("\n📋 测试用例:")
    print("-" * 80)
    
    for case in test_cases:
        # 模拟 main.py 中的当前逻辑（有问题的逻辑）
        current_logic_result = case["force"] and not case["skip_existing"]
        
        # 正确的逻辑
        correct_logic_result = case["force"] or (not case["skip_existing"])
        
        print(f"🧪 {case['name']}:")
        print(f"   - force: {case['force']}")
        print(f"   - skip_existing: {case['skip_existing']}")
        print(f"   - 当前逻辑结果 (force and not skip_existing): {current_logic_result}")
        print(f"   - 正确逻辑结果 (force or not skip_existing): {correct_logic_result}")
        
        if current_logic_result != correct_logic_result:
            print(f"   - ❌ 逻辑错误! 应该是 {correct_logic_result} 但得到 {current_logic_result}")
        else:
            print(f"   - ✅ 逻辑正确")
        
        print("-" * 80)
    
    # 分析问题
    print("\n🔍 问题分析:")
    print("当前的逻辑有问题：")
    print("  force_update = force and not skip_existing")
    print("  但是 skip_existing 默认为 True")
    print("  所以即使用户使用 --force，force_update 仍然是 False")
    print("")
    print("正确的逻辑应该是：")
    print("  force_update = force (直接使用 force 参数)")
    print("  或者更复杂的逻辑: force_update = force or (not skip_existing)")
    print("")
    print("💡 建议修复方案:")
    print("  1. 简单方案: force_update = force")
    print("  2. 完整方案: 当 --force 时，自动设置 skip_existing=False")

if __name__ == "__main__":
    test_force_parameter_logic()