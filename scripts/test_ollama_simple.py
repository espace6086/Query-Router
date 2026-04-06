#!/usr/bin/env python3
"""
简化版Ollama Qwen3:8b Query分类器测试
"""

import json
import time
import http.client
from typing import Dict, Any


class IntentType:
    """意图类型常量"""
    QUESTION = "question"
    COMMAND = "command"
    REQUEST = "request"
    GREETING = "greeting"
    FAREWELL = "farewell"
    UNKNOWN = "unknown"


class SimpleOllamaClassifier:
    """简化版Ollama分类器"""
    
    def __init__(self, base_url="localhost:11434", model="qwen3:8b"):
        self.base_url = base_url
        self.model = model
        
    def _check_connection(self) -> bool:
        """检查Ollama连接"""
        try:
            conn = http.client.HTTPConnection(self.base_url, timeout=5)
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            conn.close()
            return response.status == 200
        except:
            return False
    
    def classify(self, query: str) -> Dict[str, Any]:
        """分类查询"""
        start_time = time.time()
        
        try:
            if not self._check_connection():
                return {
                    "success": False,
                    "error_message": "无法连接到Ollama服务"
                }
            
            # 构建提示词
            system_prompt = """你是一个专业的意图分类助手。请分析用户输入的文本，识别其意图类型。

支持的意图类型：
1. question - 问题（用户在询问信息、寻求答案）
2. command - 命令（用户要求执行特定操作）
3. request - 请求（用户请求某种服务或帮助）
4. greeting - 问候（打招呼、寒暄）
5. farewell - 告别（再见、结束对话）
6. unknown - 未知意图（无法明确分类）

请严格按照JSON格式返回结果，包含以下字段：
{
  "intent": "意图类型",
  "confidence": 置信度(0-1之间的浮点数),
  "explanation": "分类理由",
  "entities": []
}

示例：
输入："今天天气怎么样？"
输出：{"intent": "question", "confidence": 0.95, "explanation": "用户在询问天气信息", "entities": []}

请只返回JSON，不要包含其他文字。"""

            user_prompt = f"请分类以下文本的意图：\n\n文本：{query}"
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            # 调用Ollama API
            conn = http.client.HTTPConnection(self.base_url, timeout=30)
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "max_tokens": 200
                }
            }
            
            headers = {"Content-Type": "application/json"}
            conn.request("POST", "/api/generate", json.dumps(payload), headers)
            response = conn.getresponse()
            
            if response.status != 200:
                return {
                    "success": False,
                    "error_message": f"Ollama API错误: {response.status}"
                }
            
            response_data = json.loads(response.read().decode())
            result_text = response_data.get("response", "").strip()
            
            # 解析结果
            result = self._parse_response(result_text)
            processing_time = time.time() - start_time
            
            return {
                "success": True,
                "result": result,
                "processing_time": processing_time
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            return {
                "success": False,
                "error_message": f"分类失败: {str(e)}",
                "processing_time": processing_time
            }
    
    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """解析响应"""
        try:
            response_text = response_text.strip()
            
            # 移除markdown标记
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            
            # 查找JSON部分
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_text = response_text[start_idx:end_idx]
                result_dict = json.loads(json_text)
                
                return {
                    "intent": result_dict.get("intent", "unknown"),
                    "confidence": float(result_dict.get("confidence", 0.0)),
                    "explanation": result_dict.get("explanation"),
                    "entities": result_dict.get("entities", [])
                }
            else:
                raise ValueError("未找到有效的JSON格式")
                
        except Exception as e:
            return {
                "intent": "unknown",
                "confidence": 0.0,
                "explanation": f"响应解析失败: {str(e)}",
                "entities": []
            }


def test_ollama_classifier():
    """测试Ollama分类器"""
    print("🤖 开始测试Ollama Qwen3:8b Query分类器...")
    
    classifier = SimpleOllamaClassifier()
    
    # 测试连接
    print("📡 检查Ollama连接...")
    if not classifier._check_connection():
        print("❌ 无法连接到Ollama服务，请确保Ollama正在运行")
        return False
    
    print("✅ Ollama连接成功")
    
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
        
        result = classifier.classify(query)
        processing_time = result.get("processing_time", 0)
        total_time += processing_time
        
        if result.get("success"):
            actual_intent = result["result"]["intent"]
            confidence = result["result"]["confidence"]
            explanation = result["result"]["explanation"]
            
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
            print(f"   ❌ 错误: {result.get('error_message')}")
    
    print("\n" + "=" * 60)
    print(f"🎯 测试结果:")
    print(f"   成功: {success_count}/{len(test_cases)} ({success_count/len(test_cases)*100:.1f}%)")
    print(f"   总耗时: {total_time:.2f}秒")
    print(f"   平均耗时: {total_time/len(test_cases):.2f}秒")
    
    return success_count >= len(test_cases) * 0.8  # 80%通过率


def demo_intelligent_responses():
    """演示智能响应"""
    print("\n🎭 智能响应演示:")
    print("=" * 40)
    
    classifier = SimpleOllamaClassifier()
    
    demo_queries = [
        "我想知道人工智能的发展历史",
        "请帮我分析一下这段代码的性能问题",
        "今天心情不太好，能聊聊天吗",
        "如何学习机器学习？"
    ]
    
    for query in demo_queries:
        print(f"\n💬 查询: {query}")
        result = classifier.classify(query)
        
        if result.get("success"):
            result_data = result["result"]
            print(f"   意图: {result_data['intent']}")
            print(f"   置信度: {result_data['confidence']:.2f}")
            print(f"   说明: {result_data['explanation']}")
        else:
            print(f"   错误: {result.get('error_message')}")


if __name__ == "__main__":
    print("🚀 Ollama Qwen3:8b Query分类器测试")
    print("请确保Ollama服务正在运行，并且qwen3:8b模型已下载")
    print()
    
    # 运行测试
    result = test_ollama_classifier()
    
    if result:
        print("\n✨ 测试通过！现在演示智能响应...")
        demo_intelligent_responses()
    
    print(f"\n🎉 测试完成！")