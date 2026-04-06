#!/usr/bin/env python3
"""
简化的微服务集成测试
直接测试SQL执行服务
"""

import requests
import json
import time


def test_sql_execution():
    """测试SQL执行服务"""
    sql_exec_url = "http://localhost:8007"
    
    print("🚀 测试SQL执行服务")
    print("=" * 50)
    
    # 测试健康检查
    print("1. 健康检查...")
    try:
        response = requests.get(f"{sql_exec_url}/health")
        if response.status_code == 200:
            print(f"✅ 服务健康: {response.json()}")
        else:
            print(f"❌ 服务不健康: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        return False
    
    # 测试SQL执行
    test_queries = [
        {
            "sql": "SELECT COUNT(*) as user_count FROM users",
            "description": "统计用户数量"
        },
        {
            "sql": "SELECT * FROM users WHERE age > 25 ORDER BY age DESC",
            "description": "查询年龄大于25的用户"
        },
        {
            "sql": "SELECT name, category, price FROM products WHERE category = 'Electronics' LIMIT 3",
            "description": "查询电子产品"
        },
        {
            "sql": "SELECT username, email, age FROM users ORDER BY created_at DESC LIMIT 2",
            "description": "查询最新用户"
        }
    ]
    
    success_count = 0
    
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n{i}. {test_case['description']}")
        print(f"   SQL: {test_case['sql']}")
        
        try:
            payload = {"sql": test_case['sql']}
            response = requests.post(
                f"{sql_exec_url}/execute",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"   ✅ 执行成功")
                    print(f"   📊 返回行数: {data.get('row_count', 0)}")
                    print(f"   ⏱️  执行时间: {data.get('execution_time', 0):.3f}秒")
                    
                    if 'data' in data and data['data']:
                        print(f"   📋 数据预览:")
                        for j, row in enumerate(data['data'][:2]):  # 只显示前2行
                            print(f"      {j+1}: {row}")
                        if len(data['data']) > 2:
                            print(f"      ... 还有 {len(data['data']) - 2} 行")
                    
                    success_count += 1
                else:
                    print(f"   ❌ 执行失败: {data.get('error_message', '未知错误')}")
            else:
                print(f"   ❌ 请求失败: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ 异常: {str(e)}")
    
    print(f"\n" + "=" * 50)
    print(f"📊 测试结果: {success_count}/{len(test_queries)} 成功")
    
    if success_count == len(test_queries):
        print("🎉 所有SQL执行测试通过！")
        return True
    else:
        print("⚠️  部分测试失败")
        return False


def simulate_sql_generation_and_execution():
    """模拟SQL生成和执行流程"""
    print("\n🔄 模拟SQL生成和执行流程")
    print("=" * 50)
    
    # 模拟的SQL生成结果
    simulated_queries = [
        {
            "user_query": "查询所有用户",
            "generated_sql": "SELECT * FROM users ORDER BY created_at DESC",
            "description": "查询所有用户"
        },
        {
            "user_query": "查询电子产品",
            "generated_sql": "SELECT name, price, stock_quantity FROM products WHERE category = 'Electronics'",
            "description": "查询电子产品信息"
        },
        {
            "user_query": "统计用户总数",
            "generated_sql": "SELECT COUNT(*) as total_users FROM users",
            "description": "统计用户总数"
        }
    ]
    
    sql_exec_url = "http://localhost:8007"
    success_count = 0
    
    for i, case in enumerate(simulated_queries, 1):
        print(f"\n📋 流程 {i}: {case['description']}")
        print(f"   用户查询: {case['user_query']}")
        print(f"   生成SQL: {case['generated_sql']}")
        
        # 执行SQL
        try:
            payload = {"sql": case['generated_sql']}
            response = requests.post(
                f"{sql_exec_url}/execute",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"   ✅ 执行成功")
                    print(f"   📊 返回数据: {json.dumps(data['data'][:2], ensure_ascii=False) if data.get('data') else '无数据'}")
                    success_count += 1
                else:
                    print(f"   ❌ 执行失败: {data.get('error_message', '未知错误')}")
            else:
                print(f"   ❌ 请求失败: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ 异常: {str(e)}")
    
    print(f"\n" + "=" * 50)
    print(f"📊 流程测试结果: {success_count}/{len(simulated_queries)} 成功")
    
    if success_count == len(simulated_queries):
        print("🎉 模拟流程测试通过！")
        return True
    else:
        print("⚠️  部分流程测试失败")
        return False


def main():
    """主函数"""
    print("🚀 微服务集成测试 (简化版)")
    print("测试SQL执行服务和模拟完整流程")
    print("=" * 60)
    
    # 测试SQL执行服务
    sql_test_success = test_sql_execution()
    
    # 模拟完整流程
    flow_test_success = simulate_sql_generation_and_execution()
    
    print("\n" + "=" * 60)
    print("🎯 总体测试结果:")
    print(f"   SQL执行服务: {'✅ 通过' if sql_test_success else '❌ 失败'}")
    print(f"   模拟完整流程: {'✅ 通过' if flow_test_success else '❌ 失败'}")
    
    if sql_test_success and flow_test_success:
        print("\n🎉 所有测试通过！SQL执行服务工作正常。")
        print("💡 注意: SQL生成服务可能需要优化Ollama连接配置。")
        return True
    else:
        print("\n⚠️  部分测试失败，请检查服务状态。")
        return False


if __name__ == "__main__":
    main()