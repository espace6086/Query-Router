#!/usr/bin/env python3
"""
简化版Query分类器测试（不依赖外部库）
"""

import asyncio
import json
import time
from enum import Enum
from typing import Dict, List, Optional, Any


class IntentType(str, Enum):
    """意图类型枚举"""
    QUESTION = "question"
    COMMAND = "command"
    REQUEST = "request"
    GREETING = "greeting"
    FAREWELL = "farewell"
    UNKNOWN = "unknown"


class SimpleClassifier:
    """简单的规则分类器"""
    
    def __init__(self):
        self.rules = {
            IntentType.GREETING: ["你好", "hello", "hi", "嗨", "早上好", "晚上好"],
            IntentType.FAREWELL: ["再见", "bye", "拜拜", "goodbye", "晚安"],
            IntentType.QUESTION: ["？", "?", "什么", "怎么", "如何", "为什么", "哪里"],
            IntentType.COMMAND: ["执行", "运行", "启动", "停止", "打开", "关闭"],
            IntentType.REQUEST: ["请", "帮", "能否", "可以", "麻烦", "希望"]
        }
    
    async def classify(self, query: str) -> Dict[str, Any]:
        """分类查询"""
        start_time = time.time()
        query_lower = query.lower()
        
        # 规则匹配
        for intent, keywords in self.rules.items():
            for keyword in keywords:
                if keyword in query_lower:
                    processing_time = time.time() - start_time
                    return {
                        "success": True,
                        "intent": intent,
                        "confidence": 0.8,
                        "processing_time": processing_time,
                        "explanation": f"匹配到关键词: {keyword}"
                    }
        
        # 未匹配到任何规则
        processing_time = time.time() - start_time
        return {
            "success": True,
            "intent": IntentType.UNKNOWN,
            "confidence": 0.5,
            "processing_time": processing_time,
            "explanation": "未匹配到明确的意图规则"
        }


async def test_simple_classifier():
    """测试简单分类器"""
    print("🧪 开始测试简化版Query分类器...")
    
    classifier = SimpleClassifier()
    
    # 测试用例
    test_cases = [
        ("你好", IntentType.GREETING),
        ("再见", IntentType.FAREWELL),
        ("今天天气怎么样？", IntentType.QUESTION),
        ("请执行备份", IntentType.COMMAND),
        ("帮我看一下", IntentType.REQUEST),
        ("abcdefg", IntentType.UNKNOWN),
    ]
    
    print("\n📋 测试用例：")
    all_passed = True
    
    for query, expected_intent in test_cases:
        result = await classifier.classify(query)
        
        actual_intent = result.get("intent")
        if actual_intent == expected_intent:
            status = "✅ 通过"
        else:
            status = "❌ 失败"
            all_passed = False
        
        print(f"{status} - 输入: '{query}' | 预期: {expected_intent} | 实际: {actual_intent}")
        print(f"    置信度: {result.get('confidence', 0):.2f} | 耗时: {result.get('processing_time', 0):.3f}秒")
        print(f"    说明: {result.get('explanation', '')}")
    
    print(f"\n🎯 测试结果: {'全部通过' if all_passed else '存在失败'}")
    
    # 演示API响应格式
    print("\n📡 API响应格式演示：")
    demo_query = "你好，今天天气怎么样？"
    demo_result = await classifier.classify(demo_query)
    print(f"查询: {demo_query}")
    print(json.dumps(demo_result, ensure_ascii=False, indent=2))
    
    return all_passed


if __name__ == "__main__":
    result = asyncio.run(test_simple_classifier())
    print(f"\n✨ 测试完成！")