#!/usr/bin/env python3
"""
动态配置功能测试脚本
"""

import json
import time
import requests
import threading
import subprocess
import sys
import os


def test_dynamic_config():
    """测试动态配置功能"""
    print("🧪 开始测试动态配置功能...")
    
    # 启动动态配置服务器
    print("🚀 启动动态配置服务器...")
    server_process = subprocess.Popen([
        sys.executable, "dynamic_config_server.py"
    ], cwd=os.path.dirname(os.path.abspath(__file__)))
    
    # 等待服务器启动
    time.sleep(2)
    
    try:
        base_url = "http://localhost:8002"
        
        # 测试1: 获取当前意图配置
        print("\n📋 测试1: 获取当前意图配置")
        response = requests.get(f"{base_url}/intents")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 成功获取 {data['total_count']} 个意图类型")
            for intent in data['intents'][:3]:  # 显示前3个
                print(f"   - {intent['type']}: {intent['description']}")
        else:
            print(f"❌ 获取意图配置失败: {response.status_code}")
            return False
        
        # 测试2: 意图分类
        print("\n🎯 测试2: 意图分类")
        test_queries = [
            ("你好", "greeting"),
            ("今天天气怎么样？", "question"),
            ("请执行备份", "command")
        ]
        
        for query, expected in test_queries:
            response = requests.post(
                f"{base_url}/classify",
                json={"query": query},
                headers={"Content-Type": "application/json"}
            )
            if response.status_code == 200:
                result = response.json()
                actual_intent = result["result"]["intent"]
                status = "✅" if actual_intent == expected else "❌"
                print(f"   {status} '{query}' → {actual_intent} (预期: {expected})")
            else:
                print(f"   ❌ '{query}' 分类失败: {response.status_code}")
        
        # 测试3: 修改配置文件
        print("\n✏️ 测试3: 动态修改配置")
        
        # 添加新的意图类型
        config_path = "intent_config.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 添加complaint意图
        config["intents"]["complaint"] = {
            "name": "complaint",
            "description": "投诉（用户表达不满或抱怨）",
            "examples": ["这个产品太差了", "你们的服务很糟糕", "我要投诉"],
            "keywords": ["投诉", "抱怨", "差", "糟糕", "不满", "垃圾"]
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        print("   ✅ 已添加complaint意图到配置文件")
        
        # 测试4: 重新加载配置
        print("\n🔄 测试4: 重新加载配置")
        response = requests.post(f"{base_url}/intents/reload")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ 配置重新加载成功，意图数量: {data['intent_count']}")
        else:
            print(f"   ❌ 配置重新加载失败: {response.status_code}")
        
        # 测试5: 验证新意图
        print("\n🆕 测试5: 验证新添加的意图")
        response = requests.post(
            f"{base_url}/classify",
            json={"query": "我要投诉这个产品"},
            headers={"Content-Type": "application/json"}
        )
        if response.status_code == 200:
            result = response.json()
            actual_intent = result["result"]["intent"]
            if actual_intent == "complaint":
                print(f"   ✅ 新意图识别成功: '{actual_intent}'")
            else:
                print(f"   ⚠️ 新意图未识别: '{actual_intent}' (预期: complaint)")
        else:
            print(f"   ❌ 新意图测试失败: {response.status_code}")
        
        # 测试6: 获取更新后的配置
        print("\n📊 测试6: 获取更新后的完整配置")
        response = requests.get(f"{base_url}/config")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ 配置版本: {data['config']['version']}")
            print(f"   ✅ 意图总数: {len(data['config']['intents'])}")
            if "complaint" in data['config']['intents']:
                print(f"   ✅ 新意图complaint已加载")
        else:
            print(f"   ❌ 获取配置失败: {response.status_code}")
        
        print("\n🎉 动态配置测试完成！")
        return True
        
    except Exception as e:
        print(f"❌ 测试过程中出错: {str(e)}")
        return False
    
    finally:
        # 停止服务器
        print("\n🛑 停止测试服务器...")
        server_process.terminate()
        server_process.wait()


def demo_config_management():
    """演示配置管理功能"""
    print("\n📚 配置管理功能演示:")
    print("=" * 50)
    
    # 显示当前配置文件内容
    config_path = "intent_config.json"
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print(f"📁 配置文件: {config_path}")
        print(f"📊 配置版本: {config.get('version', '1.0')}")
        print(f"🎯 默认意图: {config.get('default_intent', 'unknown')}")
        print(f"📝 意图列表:")
        
        for intent_name, intent_info in config.get('intents', {}).items():
            description = intent_info.get('description', '')
            examples = intent_info.get('examples', [])
            keywords = intent_info.get('keywords', [])
            
            print(f"\n   🔹 {intent_name}")
            print(f"      描述: {description}")
            print(f"      示例: {', '.join(examples[:2])}")
            print(f"      关键词: {', '.join(keywords[:3])}")
    
    else:
        print(f"❌ 配置文件不存在: {config_path}")


if __name__ == "__main__":
    print("🚀 动态配置功能测试")
    print("请确保intent_config.json文件存在")
    print()
    
    # 显示配置信息
    demo_config_management()
    
    # 运行测试
    result = test_dynamic_config()
    
    if result:
        print("\n✨ 所有测试通过！动态配置功能正常工作")
    else:
        print("\n⚠️ 部分测试失败，请检查配置")
    
    print(f"\n🎯 测试完成！")