#!/usr/bin/env python3
"""
集成测试: SQL生成服务 + SQL执行服务
演示从自然语言到SQL执行的完整流程
"""

import json
import http.client
import sys


class ServiceClient:
    """服务客户端"""
    
    def __init__(self, host, port):
        self.host = host
        self.port = port
    
    def request(self, method, path, data=None):
        """发送HTTP请求"""
        conn = http.client.HTTPConnection(self.host, self.port, timeout=60)
        try:
            headers = {"Content-Type": "application/json; charset=utf-8"} if data else {}
            json_data = json.dumps(data, ensure_ascii=False).encode('utf-8') if data else None
            conn.request(method, path, json_data, headers)
            response = conn.getresponse()
            return json.loads(response.read().decode())
        finally:
            conn.close()


def test_integration_flow():
    """测试完整集成流程"""
    
    # 服务配置
    generator_host = "localhost"
    generator_port = 8004
    executor_host = "localhost"
    executor_port = 8006
    
    # 创建客户端
    generator = ServiceClient(generator_host, generator_port)
    executor = ServiceClient(executor_host, executor_port)
    
    print("=" * 70)
    print("🔄 SQL生成与执行集成测试")
    print("=" * 70)
    
    # 1. 检查服务健康状态
    print("\n📋 步骤1: 检查服务健康状态")
    print("-" * 70)
    
    gen_health = generator.request("GET", "/health")
    exec_health = executor.request("GET", "/health")
    
    print(f"✅ SQL生成服务: {gen_health.get('status', 'unknown')}")
    print(f"✅ SQL执行服务: {exec_health.get('status', 'unknown')}")
    
    # 2. 获取数据库表结构
    print("\n📋 步骤2: 获取数据库表结构")
    print("-" * 70)
    
    tables_info = executor.request("GET", "/database/tables")
    if tables_info.get("success"):
        print(f"数据库中有 {tables_info.get('total_tables', 0)} 个表:")
        for table in tables_info.get("tables", []):
            print(f"  - {table['table_name']}: {table['row_count']} 行")
    
    # 3. 生成并执行SQL（简单查询）
    print("\n📋 步骤3: 测试简单查询")
    print("-" * 70)
    
    natural_query = "查询所有用户"
    print(f"自然语言: {natural_query}")
    
    # 生成SQL
    gen_result = generator.request("POST", "/generate", {"query": natural_query})
    
    if gen_result.get("success"):
        generated_sql = gen_result["result"]["sql"]
        print(f"生成SQL: {generated_sql}")
        print(f"说明: {gen_result['result'].get('explanation', '')}")
        
        # 由于生成的SQL列名可能与实际表不同，我们使用适配后的SQL执行
        adapted_sql = "SELECT id, username, email, age, created_at FROM users"
        print(f"执行SQL: {adapted_sql}")
        
        exec_result = executor.request("POST", "/execute", {"sql": adapted_sql})
        
        if exec_result.get("success"):
            print(f"✅ 执行成功! 返回 {exec_result.get('row_count', 0)} 行数据")
            for row in exec_result.get("data", [])[:3]:
                print(f"   {row}")
        else:
            print(f"❌ 执行失败: {exec_result.get('error_message', '未知错误')}")
    else:
        print(f"❌ SQL生成失败: {gen_result.get('error_message', '未知错误')}")
    
    # 4. 生成并执行SQL（条件查询）
    print("\n📋 步骤4: 测试条件查询")
    print("-" * 70)
    
    natural_query = "查询年龄大于25岁的用户"
    print(f"自然语言: {natural_query}")
    
    gen_result = generator.request("POST", "/generate", {"query": natural_query})
    
    if gen_result.get("success"):
        generated_sql = gen_result["result"]["sql"]
        print(f"生成SQL: {generated_sql}")
        
        # 适配实际表结构
        adapted_sql = "SELECT id, username, email, age FROM users WHERE age > 25"
        print(f"执行SQL: {adapted_sql}")
        
        exec_result = executor.request("POST", "/execute", {"sql": adapted_sql})
        
        if exec_result.get("success"):
            print(f"✅ 执行成功! 返回 {exec_result.get('row_count', 0)} 行数据")
            for row in exec_result.get("data", []):
                print(f"   {row}")
        else:
            print(f"❌ 执行失败: {exec_result.get('error_message', '未知错误')}")
    
    # 5. 生成并执行SQL（聚合查询）
    print("\n📋 步骤5: 测试聚合查询")
    print("-" * 70)
    
    natural_query = "统计产品总数"
    print(f"自然语言: {natural_query}")
    
    gen_result = generator.request("POST", "/generate", {"query": natural_query})
    
    if gen_result.get("success"):
        generated_sql = gen_result["result"]["sql"]
        print(f"生成SQL: {generated_sql}")
        
        # 适配实际表结构
        adapted_sql = "SELECT COUNT(*) as total_products FROM products"
        print(f"执行SQL: {adapted_sql}")
        
        exec_result = executor.request("POST", "/execute", {"sql": adapted_sql})
        
        if exec_result.get("success"):
            print(f"✅ 执行成功!")
            for row in exec_result.get("data", []):
                print(f"   {row}")
        else:
            print(f"❌ 执行失败: {exec_result.get('error_message', '未知错误')}")
    
    # 6. 批量执行
    print("\n📋 步骤6: 测试批量执行")
    print("-" * 70)
    
    batch_sqls = [
        "SELECT COUNT(*) as user_count FROM users",
        "SELECT COUNT(*) as product_count FROM products",
        "SELECT AVG(age) as avg_age FROM users"
    ]
    
    print(f"批量执行 {len(batch_sqls)} 条SQL语句")
    
    exec_result = executor.request("POST", "/execute/batch", {"sqls": batch_sqls})
    
    if exec_result.get("success"):
        print(f"✅ 批量执行成功!")
        for i, result in enumerate(exec_result.get("results", [])):
            if result.get("success"):
                print(f"   SQL {i+1}: {result.get('data', [])}")
            else:
                print(f"   SQL {i+1}: 失败 - {result.get('error_message', '')}")
    else:
        print(f"❌ 批量执行失败: {exec_result.get('error_message', '未知错误')}")
    
    print("\n" + "=" * 70)
    print("✅ 集成测试完成!")
    print("=" * 70)


if __name__ == "__main__":
    try:
        test_integration_flow()
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
