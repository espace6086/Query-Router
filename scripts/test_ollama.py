#!/usr/bin/env python3
"""
Ollama Qwen3:8b Query分类器测试脚本
"""

import asyncio
import sys
import os
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from query_classifier.classifier import create_classifier
from query_classifier.models import QueryRequest, IntentType


async def test_ollama_classifier():
    """测试Ollama分类器"""
    print("🤖 开始测试Ollama Qwen3:8b Query分类器...")
    
    try:
        # 创建Ollama分类器
        print("📡 正在连接Ollama服务...")
        classifier = create_classifier(
            provider_type="ollama",
            base_url="http://localhost:11434",
            model="qwen3:8b"
        )
        
        print("✅ Ollama分类器创建成功")
        
        # 测试用例
        test_cases = [
            ("你好", IntentType.GREETING),
            ("再见", IntentType.FAREWELL),
            ("今天天气怎么样？", IntentType.QUESTION),
            ("请执行系统备份", IntentType.COMMAND),
            ("帮我看一下这个文件", IntentType.REQUEST),
            ("明天会下雨吗", IntentType.QUESTION),
            ("打开音乐播放器", IntentType.COMMAND),
            ("能否帮我翻译这句话", IntentType.REQUEST),
            ("晚安", IntentType.FAREWELL),
            ("早上好", IntentType.GREETING),
        ]
        
        print(f"\n📋 开始测试 {len(test_cases)} 个用例：")
        print("=" * 60)
        
        success_count = 0
        total_time = 0
        
        for i, (query, expected_intent) in enumerate(test_cases, 1):
            print(f"\n🧪 测试 {i}/{len(test_cases)}: {query}")
            
            start_time = time.time()
            request = QueryRequest(query=query)
            response = await classifier.classify(request)
            processing_time = time.time() - start_time
            total_time += processing_time
            
            if response.success:
                actual_intent = response.result.intent
                confidence = response.result.confidence
                explanation = response.result.explanation
                
                if actual_intent == expected_intent:
                    status = "✅ 通过"
                    success_count += 1
                else:
                    status = "❌ 失败"
                
                print(f"   {status}")
                print(f"   预期: {expected_intent}")
                print(f"   实际: {actual_intent}")
                print(f"   置信度: {confidence:.2f}")
                print(f"   说明: {explanation}")
                print(f"   耗时: {processing_time:.2f}秒")
            else:
                print(f"   ❌ 错误: {response.error_message}")
        
        print("\n" + "=" * 60)
        print(f"🎯 测试结果:")
        print(f"   成功: {success_count}/{len(test_cases)} ({success_count/len(test_cases)*100:.1f}%)")
        print(f"   总耗时: {total_time:.2f}秒")
        print(f"   平均耗时: {total_time/len(test_cases):.2f}秒")
        
        # 健康检查
        print(f"\n🏥 健康检查...")
        is_healthy = await classifier.health_check()
        print(f"   {'✅ 通过' if is_healthy else '❌ 失败'}")
        
        return success_count == len(test_cases)
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False


async def demo_ollama_responses():
    """演示Ollama的智能响应"""
    print("\n🎭 Ollama智能响应演示:")
    print("=" * 40)
    
    classifier = create_classifier(
        provider_type="ollama",
        base_url="http://localhost:11434",
        model="qwen3:8b"
    )
    
    demo_queries = [
        "我想知道人工智能的发展历史",
        "请帮我分析一下这段代码的性能问题",
        "今天心情不太好，能聊聊天吗",
        "如何学习机器学习？"
    ]
    
    for query in demo_queries:
        print(f"\n💬 查询: {query}")
        request = QueryRequest(query=query)
        response = await classifier.classify(request)
        
        if response.success:
            result = response.result
            print(f"   意图: {result.intent}")
            print(f"   置信度: {result.confidence:.2f}")
            print(f"   说明: {result.explanation}")
        else:
            print(f"   错误: {response.error_message}")


if __name__ == "__main__":
    print("🚀 Ollama Qwen3:8b Query分类器测试")
    print("请确保Ollama服务正在运行，并且qwen3:8b模型已下载")
    print()
    
    # 检查Ollama服务
    try:
        import subprocess
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True)
        if 'qwen3:8b' not in result.stdout:
            print("❌ 未找到qwen3:8b模型，请先运行: ollama pull qwen3:8b")
            sys.exit(1)
    except FileNotFoundError:
        print("❌ 未找到Ollama，请先安装Ollama")
        sys.exit(1)
    
    # 运行测试
    result = asyncio.run(test_ollama_classifier())
    
    if result:
        print("\n✨ 所有测试通过！现在演示智能响应...")
        asyncio.run(demo_ollama_responses())
    
    print(f"\n🎉 测试完成！")
    sys.exit(0 if result else 1)