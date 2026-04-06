#!/usr/bin/env python3
"""
SQL生成器测试脚本
"""

import json
import time
import http.client
from typing import Dict, Any


def test_sql_generator(host="localhost", port=8004):
    """测试SQL生成器"""
    
    def make_request(method, path, data=None):
        """发送HTTP请求"""
        conn = http.client.HTTPConnection(host, port, timeout=30)
        
        try:
            if method == "GET":
                conn.request("GET", path)
            elif method == "POST":
                headers = {"Content-Type": "application/json"}
                conn.request("POST", path, json.dumps(data, ensure_ascii=False), headers)
            
            response = conn.getresponse()
            response_data = response.read().decode()
            
            if response.status == 200:
                return json.loads(response_data)
            else:
                return {"success": False, "error": f"HTTP {response.status}: {response_data}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            conn.close()
    
    print("🧪 SQL生成器测试开始")
    print("=" * 60)
    
    # 1. 测试服务状态
    print("1. 📋 测试服务状态")
    result = make_request("GET", "/")
    if result.get("success", True):
        print(f"✅ 服务运行正常: {result.get('service')}")
        print(f"   模型: {result.get('model')}")
        print(f"   数据库: {result.get('database')}")
    else:
        print(f"❌ 服务异常: {result.get('error')}")
        return
    
    # 2. 测试健康检查
    print("\n2. 🏥 测试健康检查")
    result = make_request("GET", "/health")
    if result.get("success", True):
        print(f"✅ 健康状态: {result.get('status')}")
        print(f"   Ollama连接: {result.get('ollama_connected')}")
    else:
        print(f"❌ 健康检查失败: {result.get('error')}")
    
    # 3. 测试数据库表结构
    print("\n3. 🗄️ 测试数据库表结构")
    result = make_request("GET", "/schema")
    if result.get("success", True):
        schema = result.get("schema", {})
        tables = schema.get("tables", {})
        print(f"✅ 数据库表结构加载成功")
        print(f"   表数量: {len(tables)}")
        for table_name in tables.keys():
            print(f"   - {table_name}")
    else:
        print(f"❌ 表结构获取失败: {result.get('error')}")
    
    # 4. 测试SQL生成
    print("\n4. 🔧 测试SQL生成")
    test_queries = [
        {
            "name": "简单查询",
            "query": "查询所有用户",
            "expected_type": "SELECT"
        },
        {
            "name": "条件查询", 
            "query": "查询年龄大于25岁的用户",
            "expected_type": "SELECT"
        },
        {
            "name": "连接查询",
            "query": "查询用户张三的所有订单信息",
            "expected_type": "SELECT"
        },
        {
            "name": "聚合查询",
            "query": "统计每个产品的总销量",
            "expected_type": "SELECT"
        },
        {
            "name": "插入操作",
            "query": "添加一个新用户，姓名是李四，邮箱是lisi@example.com",
            "expected_type": "INSERT"
        },
        {
            "name": "更新操作",
            "query": "将用户张三的年龄更新为30岁",
            "expected_type": "UPDATE"
        },
        {
            "name": "复杂查询",
            "query": "查询最近一周内订单金额超过1000元的订单详情",
            "expected_type": "SELECT"
        }
    ]
    
    success_count = 0
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n   4.{i} {test_case['name']}")
        print(f"   需求: {test_case['query']}")
        
        result = make_request("POST", "/generate", {"query": test_case['query']})
        
        if result.get("success"):
            sql_result = result.get("result", {})
            sql = sql_result.get("sql", "")
            explanation = sql_result.get("explanation", "")
            sql_type = sql_result.get("type", "")
            validation = sql_result.get("validation", {})
            
            print(f"   ✅ 生成成功")
            print(f"   SQL: {sql}")
            print(f"   类型: {sql_type}")
            print(f"   说明: {explanation}")
            print(f"   验证: {'✅通过' if validation.get('valid') else '❌失败'}")
            
            if validation.get("warnings"):
                print(f"   警告: {', '.join(validation['warnings'])}")
            
            if sql_type == test_case["expected_type"]:
                success_count += 1
            else:
                print(f"   ⚠️ 类型不匹配: 期望{test_case['expected_type']}, 实际{sql_type}")
        else:
            print(f"   ❌ 生成失败: {result.get('error_message', result.get('error'))}")
    
    # 5. 测试SQL验证
    print("\n5. 🔍 测试SQL验证")
    test_sqls = [
        {
            "name": "有效SELECT",
            "sql": "SELECT id, name FROM users WHERE age > 18 LIMIT 10"
        },
        {
            "name": "危险DELETE",
            "sql": "DELETE FROM users"
        },
        {
            "name": "SELECT *",
            "sql": "SELECT * FROM products"
        },
        {
            "name": "空SQL",
            "sql": ""
        }
    ]
    
    for i, test_case in enumerate(test_sqls, 1):
        print(f"\n   5.{i} {test_case['name']}")
        print(f"   SQL: {test_case['sql']}")
        
        result = make_request("POST", "/validate", {"sql": test_case['sql']})
        
        if result.get("success"):
            validation = result.get("validation", {})
            print(f"   验证结果: {'✅有效' if validation.get('valid') else '❌无效'}")
            
            if validation.get("errors"):
                print(f"   错误: {', '.join(validation['errors'])}")
            
            if validation.get("warnings"):
                print(f"   警告: {', '.join(validation['warnings'])}")
        else:
            print(f"   ❌ 验证失败: {result.get('error_message', result.get('error'))}")
    
    # 6. 测试配置重载
    print("\n6. 🔄 测试配置重载")
    result = make_request("POST", "/reload")
    if result.get("success"):
        print(f"✅ 配置重载成功")
        print(f"   版本: {result.get('config_version')}")
    else:
        print(f"❌ 配置重载失败: {result.get('error_message', result.get('error'))}")
    
    # 测试总结
    print("\n" + "=" * 60)
    print("📊 测试总结")
    print(f"✅ SQL生成测试: {success_count}/{len(test_queries)} 通过")
    print(f"🎯 成功率: {success_count/len(test_queries)*100:.1f}%")
    
    if success_count == len(test_queries):
        print("🎉 所有测试通过！SQL生成器工作正常")
    else:
        print("⚠️ 部分测试失败，请检查服务配置")


if __name__ == "__main__":
    test_sql_generator()