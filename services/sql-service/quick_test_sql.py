#!/usr/bin/env python3
"""
SQL生成器快速测试
"""

import json
import http.client


def quick_test():
    """快速测试SQL生成器"""
    host = "localhost"
    port = 8004
    
    def test_query(query_name, query_text):
        """测试单个查询"""
        conn = http.client.HTTPConnection(host, port, timeout=60)
        
        try:
            payload = {"query": query_text}
            headers = {"Content-Type": "application/json; charset=utf-8"}
            json_data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            conn.request("POST", "/generate", json_data, headers)
            
            response = conn.getresponse()
            if response.status == 200:
                result = json.loads(response.read().decode())
                if result.get("success"):
                    sql_result = result.get("result", {})
                    print(f"✅ {query_name}")
                    print(f"   SQL: {sql_result.get('sql', '')}")
                    print(f"   说明: {sql_result.get('explanation', '')}")
                    print(f"   类型: {sql_result.get('type', '')}")
                    validation = sql_result.get('validation', {})
                    print(f"   验证: {'✅通过' if validation.get('valid') else '❌失败'}")
                    print()
                    return True
                else:
                    print(f"❌ {query_name}: {result.get('error_message', '未知错误')}")
                    return False
            else:
                print(f"❌ {query_name}: HTTP {response.status}")
                return False
                
        except Exception as e:
            print(f"❌ {query_name}: {str(e)}")
            return False
        finally:
            conn.close()
    
    print("🧪 SQL生成器快速测试")
    print("=" * 50)
    
    test_cases = [
        ("简单查询", "查询所有用户"),
        ("条件查询", "查询年龄大于25岁的用户"),
        ("连接查询", "查询用户张三的所有订单"),
        ("聚合查询", "统计每个产品的总销量"),
        ("排序查询", "查询价格最高的5个产品"),
        ("分组查询", "按城市统计用户数量"),
    ]
    
    success_count = 0
    for name, query in test_cases:
        if test_query(name, query):
            success_count += 1
    
    print("=" * 50)
    print(f"📊 测试结果: {success_count}/{len(test_cases)} 通过")
    print(f"🎯 成功率: {success_count/len(test_cases)*100:.1f}%")


if __name__ == "__main__":
    quick_test()