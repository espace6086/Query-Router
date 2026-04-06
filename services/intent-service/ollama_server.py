#!/usr/bin/env python3
"""
集成Ollama Qwen3:8b的Query分类器HTTP服务
"""

import json
import time
import http.client
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading


class IntentType:
    """意图类型常量"""
    QUESTION = "question"
    COMMAND = "command"
    REQUEST = "request"
    GREETING = "greeting"
    FAREWELL = "farewell"
    UNKNOWN = "unknown"


class OllamaClassifier:
    """Ollama分类器"""
    
    def __init__(self, base_url="localhost:11434", model="qwen3:8b", config_path="intent_config.json"):
        self.base_url = base_url
        self.model = model
        self.config_path = config_path
        self._load_config()
    
    def _load_config(self):
        """加载意图配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"✅ Ollama分类器加载配置: {self.config_path}")
        except FileNotFoundError:
            print(f"⚠️ 配置文件未找到，使用默认配置: {self.config_path}")
            self._load_default_config()
        except json.JSONDecodeError as e:
            print(f"❌ 配置文件格式错误: {str(e)}，使用默认配置")
            self._load_default_config()
    
    def _load_default_config(self):
        """加载默认配置"""
        self.config = {
            "intents": {
                "question": {"description": "问题", "keywords": ["？", "?", "什么", "怎么", "如何"]},
                "command": {"description": "命令", "keywords": ["执行", "运行", "启动", "停止"]},
                "request": {"description": "请求", "keywords": ["请", "帮", "能否", "可以"]},
                "greeting": {"description": "问候", "keywords": ["你好", "hello", "hi"]},
                "farewell": {"description": "告别", "keywords": ["再见", "bye", "拜拜"]},
                "unknown": {"description": "未知意图", "keywords": []}
            },
            "default_intent": "unknown"
        }
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        print("🔄 Ollama分类器配置已重新加载")
        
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
    
    def classify(self, query: str) -> dict:
        """分类查询"""
        start_time = time.time()
        
        try:
            if not self._check_connection():
                return {
                    "success": False,
                    "error_message": "无法连接到Ollama服务"
                }
            
            # 构建动态提示词
            system_prompt = self._build_system_prompt()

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
                "processing_time": processing_time,
                "model": self.model
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            return {
                "success": False,
                "error_message": f"分类失败: {str(e)}",
                "processing_time": processing_time
            }
    
    def _build_system_prompt(self) -> str:
        """构建动态系统提示词"""
        intents = self.config.get("intents", {})
        
        prompt_parts = [
            "你是一个专业的意图分类助手。请分析用户输入的文本，识别其意图类型。",
            "",
            "支持的意图类型："
        ]
        
        for i, (intent_name, intent_info) in enumerate(intents.items(), 1):
            description = intent_info.get("description", "")
            examples = intent_info.get("examples", [])
            
            prompt_parts.append(f"{i}. {intent_name} - {description}")
            
            if examples:
                example_text = "、".join(examples[:3])  # 最多显示3个示例
                prompt_parts.append(f"   示例：{example_text}")
        
        prompt_parts.extend([
            "",
            "请严格按照JSON格式返回结果，包含以下字段：",
            "{",
            '  "intent": "意图类型",',
            '  "confidence": 置信度(0-1之间的浮点数),',
            '  "explanation": "分类理由",',
            '  "entities": []',
            "}",
            "",
            "请只返回JSON，不要包含其他文字。"
        ])
        
        return "\n".join(prompt_parts)
    
    def _parse_response(self, response_text: str) -> dict:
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


class OllamaQueryHandler(BaseHTTPRequestHandler):
    """Ollama HTTP请求处理器"""
    
    def __init__(self, *args, classifier=None, **kwargs):
        self.classifier = classifier or OllamaClassifier()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/":
            self._send_json_response({
                "service": "Query分类器微服务 (Ollama Qwen3:8b)",
                "version": "1.0.0",
                "status": "running",
                "model": "qwen3:8b",
                "description": "基于Ollama Qwen3:8b的智能意图识别服务"
            })
        elif parsed_path.path == "/health":
            # 检查Ollama连接
            is_healthy = self.classifier._check_connection()
            self._send_json_response({
                "status": "healthy" if is_healthy else "unhealthy",
                "ollama_connected": is_healthy,
                "model": "qwen3:8b",
                "version": "1.0.0",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
        elif parsed_path.path == "/intents":
            self._send_json_response({
                "intents": [
                    {"type": "question", "description": "问题", "examples": ["今天天气怎么样？", "如何学习机器学习？"]},
                    {"type": "command", "description": "命令", "examples": ["执行备份", "打开音乐播放器"]},
                    {"type": "request", "description": "请求", "examples": ["请帮我看一下", "能否帮我翻译"]},
                    {"type": "greeting", "description": "问候", "examples": ["你好", "早上好"]},
                    {"type": "farewell", "description": "告别", "examples": ["再见", "晚安"]},
                    {"type": "unknown", "description": "未知", "examples": ["无法分类的文本"]}
                ]
            })
        elif parsed_path.path == "/model":
            self._send_json_response({
                "model": "qwen3:8b",
                "provider": "Ollama",
                "base_url": "http://localhost:11434",
                "status": "connected" if self.classifier._check_connection() else "disconnected",
                "config_version": self.classifier.config.get("version", "1.0"),
                "intent_count": len(self.classifier.config.get("intents", {}))
            })
        elif parsed_path.path == "/config":
            self._send_json_response({
                "config": self.classifier.config,
                "config_path": self.classifier.config_path
            })
        elif parsed_path.path == "/intents/reload":
            try:
                self.classifier.reload_config()
                self._send_json_response({
                    "success": True,
                    "message": "Ollama意图配置重新加载成功",
                    "config_version": self.classifier.config.get("version", "1.0"),
                    "intent_count": len(self.classifier.config.get("intents", {}))
                })
            except Exception as e:
                self._send_error(500, f"重新加载配置失败: {str(e)}")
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
                
                # 调用Ollama分类
                result = self.classifier.classify(query)
                
                self._send_json_response(result)
                
            except json.JSONDecodeError:
                self._send_error(400, "无效的JSON格式")
            except Exception as e:
                self._send_error(500, f"服务器错误: {str(e)}")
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


def run_ollama_server(host="0.0.0.0", port=8003):
    """启动Ollama服务器"""
    classifier = OllamaClassifier()
    
    def handler(*args, **kwargs):
        return OllamaQueryHandler(*args, classifier=classifier, **kwargs)
    
    server = HTTPServer((host, port), handler)
    
    print(f"🚀 Query分类器微服务 (Ollama Qwen3:8b) 启动成功!")
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"🤖 模型: qwen3:8b")
    print(f"📚 API接口:")
    print(f"   GET  /               - 服务信息")
    print(f"   GET  /health         - 健康检查")
    print(f"   GET  /model          - 模型信息")
    print(f"   GET  /config         - 当前配置")
    print(f"   GET  /intents        - 支持的意图类型")
    print(f"   POST /classify       - 意图分类")
    print(f"   POST /intents/reload - 重新加载配置")
    print(f"🔧 测试命令:")
    print(f"   curl -X GET http://{host}:{port}/")
    print(f"   curl -X GET http://{host}:{port}/model")
    print(f"   curl -X POST http://{host}:{port}/classify -H 'Content-Type: application/json' -d '{{\"query\":\"你好\"}}'")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        server.shutdown()


if __name__ == "__main__":
    run_ollama_server()