#!/usr/bin/env python3
"""
支持动态配置的简化版Query分类器HTTP服务
"""

import json
import time
import asyncio
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import os


class IntentType:
    """意图类型常量"""
    QUESTION = "question"
    COMMAND = "command"
    REQUEST = "request"
    GREETING = "greeting"
    FAREWELL = "farewell"
    UNKNOWN = "unknown"


class IntentConfig:
    """简化版意图配置管理器"""
    
    def __init__(self, config_path="intent_config.json"):
        self.config_path = config_path
        self._config = None
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
            print(f"✅ 意图配置加载成功: {self.config_path}")
        except FileNotFoundError:
            print(f"⚠️ 意图配置文件未找到，使用默认配置: {self.config_path}")
            self._load_default_config()
        except json.JSONDecodeError as e:
            print(f"❌ 意图配置文件格式错误: {str(e)}，使用默认配置")
            self._load_default_config()
    
    def _load_default_config(self):
        """加载默认配置"""
        self._config = {
            "intents": {
                "question": {
                    "name": "question",
                    "description": "问题（用户在询问信息、寻求答案）",
                    "examples": ["今天天气怎么样？"],
                    "keywords": ["？", "?", "什么", "怎么", "如何"]
                },
                "command": {
                    "name": "command",
                    "description": "命令（用户要求执行特定操作）",
                    "examples": ["执行备份"],
                    "keywords": ["执行", "运行", "启动", "停止"]
                },
                "request": {
                    "name": "request",
                    "description": "请求（用户请求某种服务或帮助）",
                    "examples": ["请帮我看一下"],
                    "keywords": ["请", "帮", "能否", "可以"]
                },
                "greeting": {
                    "name": "greeting",
                    "description": "问候（打招呼、寒暄）",
                    "examples": ["你好"],
                    "keywords": ["你好", "hello", "hi"]
                },
                "farewell": {
                    "name": "farewell",
                    "description": "告别（再见、结束对话）",
                    "examples": ["再见"],
                    "keywords": ["再见", "bye", "拜拜"]
                },
                "unknown": {
                    "name": "unknown",
                    "description": "未知意图（无法明确分类）",
                    "examples": ["无法理解的文本"],
                    "keywords": []
                }
            },
            "default_intent": "unknown",
            "version": "1.0"
        }
    
    def get_intents(self):
        """获取所有意图配置"""
        return self._config.get("intents", {})
    
    def get_intent_names(self):
        """获取所有意图名称"""
        return list(self.get_intents().keys())
    
    def get_intent_info(self, intent_name):
        """获取特定意图信息"""
        return self.get_intents().get(intent_name)
    
    def get_intent_keywords(self, intent_name):
        """获取意图关键词"""
        intent_info = self.get_intent_info(intent_name)
        return intent_info.get("keywords", []) if intent_info else []
    
    def get_default_intent(self):
        """获取默认意图"""
        return self._config.get("default_intent", "unknown")
    
    def get_api_response_format(self):
        """获取API响应格式的意图列表"""
        intents = self.get_intents()
        return [
            {
                "type": intent_name,
                "description": intent_info.get("description", ""),
                "examples": intent_info.get("examples", [])
            }
            for intent_name, intent_info in intents.items()
        ]
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        print("🔄 意图配置已重新加载")


class SimpleClassifier:
    """简单的规则分类器（支持动态配置）"""
    
    def __init__(self, config_path="intent_config.json"):
        self.config = IntentConfig(config_path)
    
    async def classify(self, query: str) -> dict:
        """分类查询"""
        start_time = time.time()
        query_lower = query.lower()
        
        # 使用动态配置进行规则匹配
        intents = self.config.get_intents()
        
        for intent_name, intent_info in intents.items():
            keywords = intent_info.get("keywords", [])
            for keyword in keywords:
                if keyword in query_lower:
                    processing_time = time.time() - start_time
                    return {
                        "success": True,
                        "result": {
                            "intent": intent_name,
                            "confidence": 0.8,
                            "explanation": f"匹配到关键词: {keyword}",
                            "entities": []
                        },
                        "processing_time": processing_time
                    }
        
        # 未匹配到任何规则
        processing_time = time.time() - start_time
        default_intent = self.config.get_default_intent()
        return {
            "success": True,
            "result": {
                "intent": default_intent,
                "confidence": 0.5,
                "explanation": "未匹配到明确的意图规则",
                "entities": []
            },
            "processing_time": processing_time
        }


class DynamicConfigHandler(BaseHTTPRequestHandler):
    """支持动态配置的HTTP请求处理器"""
    
    def __init__(self, *args, classifier=None, **kwargs):
        self.classifier = classifier or SimpleClassifier()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/":
            self._send_json_response({
                "service": "Query分类器微服务（动态配置版）",
                "version": "1.0.0",
                "status": "running",
                "description": "支持动态配置的意图识别服务",
                "config_version": self.classifier.config._config.get("version", "1.0"),
                "intent_count": len(self.classifier.config.get_intents())
            })
        elif parsed_path.path == "/health":
            self._send_json_response({
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
        elif parsed_path.path == "/intents":
            self._send_json_response({
                "intents": self.classifier.config.get_api_response_format(),
                "config_version": self.classifier.config._config.get("version", "1.0"),
                "total_count": len(self.classifier.config.get_intents())
            })
        elif parsed_path.path == "/config":
            # 显示当前配置
            self._send_json_response({
                "config": self.classifier.config._config,
                "config_path": self.classifier.config.config_path
            })
        else:
            self._send_error(404, "接口不存在")
    
    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/classify":
            try:
                # 读取请求体
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                query = request_data.get('query', '')
                if not query:
                    self._send_error(400, "缺少query参数")
                    return
                
                # 异步分类
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(self.classifier.classify(query))
                loop.close()
                
                self._send_json_response(result)
                
            except json.JSONDecodeError:
                self._send_error(400, "无效的JSON格式")
            except Exception as e:
                self._send_error(500, f"服务器错误: {str(e)}")
        
        elif parsed_path.path == "/intents/reload":
            try:
                self.classifier.config.reload_config()
                self._send_json_response({
                    "success": True,
                    "message": "意图配置重新加载成功",
                    "config_version": self.classifier.config._config.get("version", "1.0"),
                    "intent_count": len(self.classifier.config.get_intents())
                })
            except Exception as e:
                self._send_error(500, f"重新加载配置失败: {str(e)}")
        
        else:
            self._send_error(404, "接口不存在")
    
    def _send_json_response(self, data, status_code=200):
        """发送JSON响应"""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        response_data = json.dumps(data, ensure_ascii=False, indent=2)
        self.wfile.write(response_data.encode('utf-8'))
    
    def _send_error(self, status_code, message):
        """发送错误响应"""
        self._send_json_response({
            "success": False,
            "error_message": message
        }, status_code)
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")


def run_dynamic_config_server(host="0.0.0.0", port=8002):
    """启动动态配置服务器"""
    classifier = SimpleClassifier()
    
    def handler(*args, **kwargs):
        return DynamicConfigHandler(*args, classifier=classifier, **kwargs)
    
    server = HTTPServer((host, port), handler)
    
    print(f"🚀 Query分类器微服务（动态配置版）启动成功!")
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"📁 配置文件: {classifier.config.config_path}")
    print(f"🎯 意图数量: {len(classifier.config.get_intents())}")
    print(f"📚 API接口:")
    print(f"   GET  /               - 服务信息")
    print(f"   GET  /health         - 健康检查")
    print(f"   GET  /intents        - 支持的意图类型")
    print(f"   GET  /config         - 当前配置")
    print(f"   POST /classify       - 意图分类")
    print(f"   POST /intents/reload - 重新加载配置")
    print(f"🔧 测试命令:")
    print(f"   curl -X GET http://{host}:{port}/")
    print(f"   curl -X GET http://{host}:{port}/intents")
    print(f"   curl -X POST http://{host}:{port}/intents/reload")
    print(f"   curl -X POST http://{host}:{port}/classify -H 'Content-Type: application/json' -d '{{\"query\":\"你好\"}}'")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        server.shutdown()


if __name__ == "__main__":
    run_dynamic_config_server()