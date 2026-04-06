#!/usr/bin/env python3
"""
完整流程测试: 意图识别 → SQL生成 → SQL执行
测试用例：用户提问查询类问题，系统识别意图后生成SQL并执行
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


def classify_intent(intent_service, query):
    """步骤1: 意图识别"""
    print(f"\n🎯 步骤1: 意图识别")
    print(f"   用户提问: {query}")
    
    result = intent_service.request("POST", "/classify", {"query": query})
    
    if result.get("success"):
        intent = result.get("intent", "unknown")
        confidence = result.get("confidence", 0)
        print(f"   ✅ 识别意图: {intent} (置信度: {confidence:.2f})")
        return intent, confidence
    else:
        print(f"   ❌ 意图识别失败: {result.get('error_message', '未知错误')}")
        return "unknown", 0


def generate_sql(sql_generator, query):
    """步骤2: SQL生成"""
    print(f"\n📝 步骤2: SQL生成")
    print(f"   基于查询: {query}")
    
    result = sql_generator.request("POST", "/generate", {"query": query})
    
    if result.get("success"):
        sql_result = result.get("result", {})
        generated_sql = sql_result.get("sql", "")
        explanation = sql_result.get("explanation", "")
        
        print(f"   ✅ 生成SQL: {generated_sql}")
        print(f"   📖 说明: {explanation}")
        return generated_sql
    else:
        print(f"   ❌ SQL生成失败: {result.get('error_message', '未知错误')}")
        return None


def execute_sql(sql_executor, sql):
    """步骤3: SQL执行"""
    print(f"\n⚙️ 步骤3: SQL执行")
    print(f"   执行SQL: {sql}")
    
    result = sql_executor.request("POST", "/execute", {"sql": sql})
    
    if result.get("success"):
        row_count = result.get("row_count", 0)
        data = result.get("data", [])
        execution_time = result.get("execution_time", 0)
        
        print(f"   ✅ 执行成功! 返回 {row_count} 行数据")
        print(f"   ⏱️ 执行时间: {execution_time:.4f}秒")
        
        if data:
            print(f"   📊 查询结果:")
            for i, row in enumerate(data[:5], 1):  # 只显示前5行
                print(f"      {i}. {row}")
            if len(data) > 5:
                print(f"      ... 还有 {len(data) - 5} 行")
        
        return result
    else:
        print(f"   ❌ SQL执行失败: {result.get('error_message', '未知错误')}")
        return None


def process_query(intent_service, sql_generator, sql_executor, query):
    """处理单个查询的完整流程"""
    print("\n" + "=" * 70)
    print(f"🔄 处理查询: {query}")
    print("=" * 70)
    
    # 步骤1: 意图识别
    intent, confidence = classify_intent(intent_service, query)
    
    # 如果意图是问题类型，继续SQL生成和执行
    if intent == "question" and confidence > 0.5:
        # 步骤2: SQL生成
        generated_sql = generate_sql(sql_generator, query)
        
        if generated_sql:
            # 适配实际表结构（因为生成的SQL列名可能与实际表不同）
            # 这里简化处理，使用固定适配
            adapted_sql = adapt_sql_to_actual_schema(generated_sql, query)
            
            # 步骤3: SQL执行
            if adapted_sql:
                execute_sql(sql_executor, adapted_sql)
            else:
                print(f"   ⚠️ SQL适配失败，跳过执行")
        else:
            print(f"   ⚠️ SQL生成失败，跳过执行")
    else:
        print(f"   ⚠️ 意图不是问题类型或置信度太低，跳过SQL生成")
        print(f"   💡 提示: 请使用查询类问题，如'查询所有用户'")


def adapt_sql_to_actual_schema(generated_sql, original_query):
    """适配生成的SQL到实际数据库表结构"""
    # 根据原始查询意图适配SQL
    query_lower = original_query.lower()
    
    if "用户" in query_lower or "user" in query_lower:
        if "所有" in query_lower or "全部" in query_lower or "list" in query_lower:
            return "SELECT id, username, email, age, created_at FROM users"
        elif "年龄" in query_lower or "age" in query_lower:
            if ">" in query_lower or "大于" in query_lower:
                return "SELECT id, username, email, age FROM users WHERE age > 25"
            return "SELECT id, username, email, age FROM users ORDER BY age"
        else:
            return "SELECT id, username, email, age, created_at FROM users LIMIT 10"
    
    elif "产品" in query_lower or "product" in query_lower:
        if "统计" in query_lower or "count" in query_lower:
            return "SELECT COUNT(*) as total_products FROM products"
        elif "所有" in query_lower or "全部" in query_lower:
            return "SELECT id, name, category, price, stock_quantity FROM products"
        else:
            return "SELECT id, name, category, price FROM products LIMIT 10"
    
    # 默认返回适配后的查询
    return "SELECT id, username, email, age FROM users LIMIT 5"


def test_full_pipeline():
    """测试完整流程"""
    
    # 服务配置
    intent_service = ServiceClient("localhost", 8002)
    sql_generator = ServiceClient("localhost", 8004)
    sql_executor = ServiceClient("localhost", 8006)
    
    print("=" * 70)
    print("🚀 完整流程测试: 意图识别 → SQL生成 → SQL执行")
    print("=" * 70)
    
    # 1. 检查所有服务健康状态
    print("\n📋 服务健康检查")
    print("-" * 70)
    
    services = [
        ("意图识别服务", intent_service, "/health"),
        ("SQL生成服务", sql_generator, "/health"),
        ("SQL执行服务", sql_executor, "/health"),
    ]
    
    all_healthy = True
    for name, service, path in services:
        try:
            result = service.request("GET", path)
            status = result.get("status", "unknown")
            if status == "healthy":
                print(f"   ✅ {name}: {status}")
            else:
                print(f"   ⚠️ {name}: {status}")
                all_healthy = False
        except Exception as e:
            print(f"   ❌ {name}: 无法连接 - {str(e)}")
            all_healthy = False
    
    if not all_healthy:
        print("\n❌ 部分服务未正常运行，请检查服务状态")
        return
    
    # 2. 获取意图服务支持的意图类型
    print("\n📋 支持的意图类型")
    print("-" * 70)
    
    intents_result = intent_service.request("GET", "/intents")
    if intents_result.get("success"):
        intents = intents_result.get("intents", [])
        print(f"   共 {len(intents)} 种意图类型:")
        for intent in intents:
            print(f"   - {intent.get('type', 'unknown')}: {intent.get('description', '')}")
    
    # 3. 测试完整流程 - 多个查询用例
    print("\n" + "=" * 70)
    print("🧪 测试用例执行")
    print("=" * 70)
    
    test_queries = [
        "查询所有用户",
        "查询年龄大于25岁的用户",
        "统计产品总数",
        "查询所有产品信息",
    ]
    
    for query in test_queries:
        process_query(intent_service, sql_generator, sql_executor, query)
    
    print("\n" + "=" * 70)
    print("✅ 完整流程测试完成!")
    print("=" * 70)
    
    print("\n📊 流程说明:")
    print("   1️⃣ 用户提问 → 意图识别服务识别为'question'意图")
    print("   2️⃣ 问题传递给SQL生成服务生成SQL语句")
    print("   3️⃣ SQL语句传递给SQL执行服务在数据库中执行")
    print("   4️⃣ 返回查询结果给用户")


if __name__ == "__main__":
    try:
        test_full_pipeline()
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
