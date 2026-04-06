#!/usr/bin/env python3
"""
微服务流程演示脚本
展示从SQL生成到SQL执行的完整流程
"""

import requests
import json
import time
import sys


class ServiceFlowDemo:
    """服务流程演示类"""
    
    def __init__(self, sql_gen_url="http://localhost:8005", sql_exec_url="http://localhost:8007"):
        self.sql_gen_url = sql_gen_url
        self.sql_exec_url = sql_exec_url
        self.session = requests.Session()
    
    def show_banner(self):
        """显示横幅"""
        print("🎯 Query-Router 微服务流程演示")
        print("=" * 60)
        print("📋 演示流程: 用户查询 → SQL生成 → SQL执行 → 返回结果")
        print(f"🔧 SQL生成服务: {self.sql_gen_url}")
        print(f"⚡ SQL执行服务: {self.sql_exec_url}")
        print("=" * 60)
    
    def check_services(self):
        """检查服务状态"""
        print("\n🔍 检查服务状态...")
        
        # 检查SQL生成服务
        try:
            response = self.session.get(f"{self.sql_gen_url}/health", timeout=5)
            if response.status_code == 200:
                print(f"✅ SQL生成服务: 健康")
                sql_gen_ok = True
            else:
                print(f"❌ SQL生成服务: 不健康 ({response.status_code})")
                sql_gen_ok = False
        except:
            print(f"❌ SQL生成服务: 连接失败")
            sql_gen_ok = False
        
        # 检查SQL执行服务
        try:
            response = self.session.get(f"{self.sql_exec_url}/health", timeout=5)
            if response.status_code == 200:
                print(f"✅ SQL执行服务: 健康")
                sql_exec_ok = True
            else:
                print(f"❌ SQL执行服务: 不健康 ({response.status_code})")
                sql_exec_ok = False
        except:
            print(f"❌ SQL执行服务: 连接失败")
            sql_exec_ok = False
        
        return sql_gen_ok, sql_exec_ok
    
    def generate_sql_with_fallback(self, query):
        """生成SQL，如果失败则使用备用SQL"""
        print(f"\n🎯 步骤1: 生成SQL")
        print(f"📝 用户查询: {query}")
        
        try:
            payload = {"query": query}
            response = self.session.post(
                f"{self.sql_gen_url}/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('sql'):
                    sql = data['sql'].strip()
                    print(f"✅ 生成SQL: {sql}")
                    return sql, "自动生成"
                else:
                    print(f"⚠️  SQL生成失败: {data.get('error_message', '未知错误')}")
            else:
                print(f"⚠️  SQL生成请求失败: {response.status_code}")
        except Exception as e:
            print(f"⚠️  SQL生成异常: {str(e)}")
        
        # 备用SQL映射
        fallback_sqls = {
            "查询所有用户": "SELECT * FROM users ORDER BY created_at DESC",
            "查询用户总数": "SELECT COUNT(*) as total_users FROM users",
            "查询电子产品": "SELECT name, price, stock_quantity FROM products WHERE category = 'Electronics'",
            "查询年龄大于25的用户": "SELECT * FROM users WHERE age > 25 ORDER BY age DESC",
            "查询价格最高的商品": "SELECT * FROM products ORDER BY price DESC LIMIT 1",
            "查询最新注册的用户": "SELECT * FROM users ORDER BY created_at DESC LIMIT 3"
        }
        
        fallback_sql = fallback_sqls.get(query, f"SELECT '演示查询: {query}' as result")
        print(f"🔄 使用备用SQL: {fallback_sql}")
        return fallback_sql, "备用映射"
    
    def execute_sql(self, sql):
        """执行SQL"""
        print(f"\n⚡ 步骤2: 执行SQL")
        print(f"🔧 执行语句: {sql}")
        
        try:
            payload = {"sql": sql}
            response = self.session.post(
                f"{self.sql_exec_url}/execute",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"✅ 执行成功")
                    print(f"📊 返回行数: {data.get('row_count', 0)}")
                    print(f"⏱️  执行时间: {data.get('execution_time', 0):.3f}秒")
                    return data
                else:
                    print(f"❌ 执行失败: {data.get('error_message', '未知错误')}")
                    return None
            else:
                print(f"❌ 执行请求失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ 执行异常: {str(e)}")
            return None
    
    def display_results(self, result, sql_source):
        """显示结果"""
        print(f"\n📋 步骤3: 显示结果")
        print(f"🔍 SQL来源: {sql_source}")
        
        if not result:
            print("❌ 无结果可显示")
            return
        
        if 'data' in result and result['data']:
            print(f"📊 查询结果 ({len(result['data'])} 行):")
            for i, row in enumerate(result['data'][:5], 1):  # 只显示前5行
                print(f"   {i}. {json.dumps(row, ensure_ascii=False)}")
            
            if len(result['data']) > 5:
                print(f"   ... 还有 {len(result['data']) - 5} 行")
        else:
            print("📊 查询结果: 无数据")
        
        print(f"📈 性能指标:")
        print(f"   - SQL类型: {result.get('sql_type', 'Unknown')}")
        print(f"   - 执行时间: {result.get('execution_time', 0):.3f}秒")
        print(f"   - 返回行数: {result.get('row_count', 0)}")
    
    def run_demo(self, query):
        """运行演示"""
        print(f"\n🚀 开始演示: {query}")
        print("-" * 40)
        
        # 生成SQL
        sql, sql_source = self.generate_sql_with_fallback(query)
        
        # 执行SQL
        result = self.execute_sql(sql)
        
        # 显示结果
        self.display_results(result, sql_source)
        
        print("-" * 40)
        return result is not None
    
    def run_interactive_demo(self):
        """运行交互式演示"""
        print("\n🎮 交互式演示模式")
        print("输入查询语句，输入 'quit' 退出")
        print("-" * 40)
        
        while True:
            try:
                query = input("\n📝 请输入查询: ").strip()
                if query.lower() in ['quit', 'exit', '退出']:
                    print("👋 演示结束")
                    break
                
                if not query:
                    continue
                
                self.run_demo(query)
                
            except KeyboardInterrupt:
                print("\n👋 演示结束")
                break
            except Exception as e:
                print(f"❌ 演示异常: {str(e)}")
    
    def run_batch_demo(self):
        """运行批量演示"""
        print("\n📋 批量演示模式")
        
        demo_queries = [
            "查询所有用户",
            "查询用户总数", 
            "查询电子产品",
            "查询年龄大于25的用户",
            "查询价格最高的商品",
            "查询最新注册的用户"
        ]
        
        success_count = 0
        
        for i, query in enumerate(demo_queries, 1):
            print(f"\n{'='*60}")
            print(f"演示 {i}/{len(demo_queries)}: {query}")
            print(f"{'='*60}")
            
            if self.run_demo(query):
                success_count += 1
            
            time.sleep(1)  # 避免请求过快
        
        print(f"\n{'='*60}")
        print(f"📊 批量演示结果: {success_count}/{len(demo_queries)} 成功")
        
        if success_count == len(demo_queries):
            print("🎉 所有演示都成功完成！")
        else:
            print("⚠️  部分演示失败")
        
        return success_count == len(demo_queries)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='微服务流程演示脚本')
    parser.add_argument('--sql-gen-url', type=str, default='http://localhost:8005', help='SQL生成服务地址')
    parser.add_argument('--sql-exec-url', type=str, default='http://localhost:8007', help='SQL执行服务地址')
    parser.add_argument('--mode', type=str, choices=['batch', 'interactive', 'single'], 
                       default='batch', help='演示模式')
    parser.add_argument('--query', type=str, help='单个查询（仅single模式）')
    
    args = parser.parse_args()
    
    demo = ServiceFlowDemo(args.sql_gen_url, args.sql_exec_url)
    demo.show_banner()
    
    # 检查服务状态
    sql_gen_ok, sql_exec_ok = demo.check_services()
    
    if not sql_exec_ok:
        print("\n❌ SQL执行服务不可用，演示无法继续")
        sys.exit(1)
    
    if not sql_gen_ok:
        print("\n⚠️  SQL生成服务不可用，将使用备用SQL")
    
    # 运行演示
    if args.mode == 'interactive':
        demo.run_interactive_demo()
    elif args.mode == 'single':
        if not args.query:
            print("❌ single模式需要指定--query参数")
            sys.exit(1)
        demo.run_demo(args.query)
    else:  # batch mode
        success = demo.run_batch_demo()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()