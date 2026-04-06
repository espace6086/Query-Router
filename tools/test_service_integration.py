#!/usr/bin/env python3
"""
微服务集成测试脚本
测试从SQL生成服务发送SQL到SQL执行服务
"""

import requests
import json
import time
import sys


class ServiceIntegrationTester:
    """服务集成测试类"""
    
    def __init__(self, sql_gen_url="http://localhost:8005", sql_exec_url="http://localhost:8007"):
        self.sql_gen_url = sql_gen_url
        self.sql_exec_url = sql_exec_url
        self.session = requests.Session()
    
    def test_sql_generation_service(self):
        """测试SQL生成服务"""
        print("🔍 测试SQL生成服务...")
        try:
            response = self.session.get(f"{self.sql_gen_url}/health")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ SQL生成服务健康: {data}")
                return True
            else:
                print(f"❌ SQL生成服务不健康: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ SQL生成服务连接失败: {str(e)}")
            return False
    
    def test_sql_execution_service(self):
        """测试SQL执行服务"""
        print("\n🔍 测试SQL执行服务...")
        try:
            response = self.session.get(f"{self.sql_exec_url}/health")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ SQL执行服务健康: {data}")
                return True
            else:
                print(f"❌ SQL执行服务不健康: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ SQL执行服务连接失败: {str(e)}")
            return False
    
    def generate_sql(self, query):
        """从SQL生成服务生成SQL"""
        print(f"\n🔍 生成SQL: {query}")
        try:
            payload = {"query": query}
            response = self.session.post(
                f"{self.sql_gen_url}/generate",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    sql = data.get('sql', '')
                    print(f"✅ 生成的SQL: {sql}")
                    return sql
                else:
                    print(f"❌ SQL生成失败: {data.get('error', '未知错误')}")
                    return None
            else:
                print(f"❌ SQL生成请求失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ SQL生成异常: {str(e)}")
            return None
    
    def execute_sql(self, sql, params=None):
        """在SQL执行服务执行SQL"""
        print(f"\n🔍 执行SQL: {sql}")
        try:
            payload = {"sql": sql}
            if params:
                payload["params"] = params
                
            response = self.session.post(
                f"{self.sql_exec_url}/execute",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"✅ SQL执行成功")
                    print(f"   执行时间: {data.get('execution_time', 0):.3f}秒")
                    print(f"   返回行数: {data.get('row_count', 0)}")
                    if 'data' in data:
                        print(f"   数据: {json.dumps(data['data'], ensure_ascii=False, indent=2)}")
                    return data
                else:
                    print(f"❌ SQL执行失败: {data.get('error_message', '未知错误')}")
                    return None
            else:
                print(f"❌ SQL执行请求失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ SQL执行异常: {str(e)}")
            return None
    
    def test_complete_flow(self, query, params=None):
        """测试完整的查询流程"""
        print(f"\n🚀 测试完整查询流程: {query}")
        print("=" * 60)
        
        # 1. 生成SQL
        sql = self.generate_sql(query)
        if not sql:
            return False
        
        # 2. 执行SQL
        result = self.execute_sql(sql, params)
        if not result:
            return False
        
        print(f"✅ 完整流程测试成功!")
        return True
    
    def run_integration_tests(self):
        """运行集成测试"""
        print("🚀 开始微服务集成测试")
        print(f"📍 SQL生成服务: {self.sql_gen_url}")
        print(f"📍 SQL执行服务: {self.sql_exec_url}")
        print("=" * 60)
        
        # 测试服务健康状态
        if not self.test_sql_generation_service():
            return False
        
        if not self.test_sql_execution_service():
            return False
        
        # 测试用例
        test_cases = [
            {
                "query": "查询所有用户",
                "description": "简单查询测试"
            },
            {
                "query": "查询年龄大于25的用户",
                "description": "条件查询测试"
            },
            {
                "query": "查询电子产品类别的商品",
                "description": "分类查询测试"
            },
            {
                "query": "统计用户总数",
                "description": "聚合查询测试"
            },
            {
                "query": "查询价格最高的商品",
                "description": "排序查询测试"
            }
        ]
        
        passed = 0
        total = len(test_cases)
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📋 测试用例 {i}/{total}: {test_case['description']}")
            print(f"   查询: {test_case['query']}")
            
            if self.test_complete_flow(test_case['query']):
                passed += 1
                print(f"✅ 测试用例 {i} 通过")
            else:
                print(f"❌ 测试用例 {i} 失败")
            
            time.sleep(1)  # 避免请求过快
        
        print("\n" + "=" * 60)
        print(f"📊 集成测试结果: {passed}/{total} 通过")
        
        if passed == total:
            print("🎉 所有集成测试通过！")
            return True
        else:
            print("⚠️  部分集成测试失败")
            return False
    
    def test_direct_sql_execution(self):
        """测试直接SQL执行"""
        print("\n🔍 测试直接SQL执行...")
        
        test_sqls = [
            "SELECT COUNT(*) as user_count FROM users",
            "SELECT * FROM products WHERE category = 'Electronics' LIMIT 2",
            "SELECT username, age FROM users WHERE age > 25 ORDER BY age DESC"
        ]
        
        for i, sql in enumerate(test_sqls, 1):
            print(f"\n📋 直接SQL测试 {i}: {sql}")
            result = self.execute_sql(sql)
            if result:
                print(f"✅ 直接SQL测试 {i} 通过")
            else:
                print(f"❌ 直接SQL测试 {i} 失败")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='微服务集成测试脚本')
    parser.add_argument('--sql-gen-url', type=str, default='http://localhost:8005', help='SQL生成服务地址')
    parser.add_argument('--sql-exec-url', type=str, default='http://localhost:8007', help='SQL执行服务地址')
    parser.add_argument('--test', type=str, choices=['health', 'direct', 'integration', 'all'], 
                       default='all', help='指定测试类型')
    parser.add_argument('--query', type=str, help='测试特定查询')
    
    args = parser.parse_args()
    
    tester = ServiceIntegrationTester(args.sql_gen_url, args.sql_exec_url)
    
    if args.test == 'health':
        success = tester.test_sql_generation_service() and tester.test_sql_execution_service()
    elif args.test == 'direct':
        success = tester.test_sql_execution_service()
        if success:
            tester.test_direct_sql_execution()
    elif args.test == 'integration':
        success = tester.run_integration_tests()
    elif args.test == 'all':
        success = tester.run_integration_tests()
        if success:
            tester.test_direct_sql_execution()
    
    if args.query:
        print(f"\n🔍 测试特定查询: {args.query}")
        success = tester.test_complete_flow(args.query)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()