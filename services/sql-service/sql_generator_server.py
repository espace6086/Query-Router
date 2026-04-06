#!/usr/bin/env python3
"""
SQL生成智能体微服务
基于LLM的PostgreSQL SQL语句生成服务
"""

import json
import time
import http.client
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import re
import os
from typing import Dict, List, Any, Optional


class SQLGenerator:
    """SQL生成器"""
    
    def __init__(self, base_url=None, model=None, config_path=None, **kwargs):
        """
        初始化SQL生成器
        
        Args:
            base_url (str, optional): Ollama服务地址，默认从环境变量OLLAMA_BASE_URL获取
            model (str, optional): LLM模型名称，默认从环境变量OLLAMA_MODEL获取  
            config_path (str, optional): 配置文件路径，默认从环境变量SQL_CONFIG_PATH获取
            **kwargs: 其他配置参数
        """
        # 参数优先级：直接传入 > 环境变量 > 默认值
        self.base_url = base_url or os.getenv('OLLAMA_BASE_URL', 'localhost:11434')
        self.model = model or os.getenv('OLLAMA_MODEL', 'qwen3:8b')
        self.config_path = config_path or os.getenv('SQL_CONFIG_PATH', 'sql_config.json')
        
        # 其他可选参数
        self.timeout = kwargs.get('timeout', int(os.getenv('OLLAMA_TIMEOUT', '30')))
        self.max_tokens = kwargs.get('max_tokens', int(os.getenv('OLLAMA_MAX_TOKENS', '500')))
        self.temperature = kwargs.get('temperature', float(os.getenv('OLLAMA_TEMPERATURE', '0.1')))
        self.top_p = kwargs.get('top_p', float(os.getenv('OLLAMA_TOP_P', '0.9')))
        
        # 验证必要参数
        self._validate_config()
        
        # 加载配置
        self._load_config()
        
        print(f"🔧 SQL生成器配置:")
        print(f"   Ollama地址: {self.base_url}")
        print(f"   模型: {self.model}")
        print(f"   配置文件: {self.config_path}")
        print(f"   超时时间: {self.timeout}s")
        print(f"   最大令牌: {self.max_tokens}")
    
    def _validate_config(self):
        """验证配置参数"""
        if not self.base_url or not self.base_url.strip():
            raise ValueError("Ollama服务地址不能为空")
        if not self.model or not self.model.strip():
            raise ValueError("LLM模型名称不能为空")
        if not self.config_path or not self.config_path.strip():
            raise ValueError("配置文件路径不能为空")
        
        # 验证数值参数
        if self.timeout <= 0:
            raise ValueError("超时时间必须大于0")
        if self.max_tokens <= 0:
            raise ValueError("最大令牌数必须大于0")
        if not 0 <= self.temperature <= 2:
            raise ValueError("温度参数必须在0-2之间")
        if not 0 <= self.top_p <= 1:
            raise ValueError("top_p参数必须在0-1之间")
    
    def _load_config(self):
        """加载SQL生成配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"✅ SQL生成器加载配置: {self.config_path}")
        except FileNotFoundError:
            print(f"⚠️ 配置文件未找到，使用默认配置: {self.config_path}")
            self._load_default_config()
        except json.JSONDecodeError as e:
            print(f"❌ 配置文件格式错误: {str(e)}，使用默认配置")
            self._load_default_config()
    
    def _load_default_config(self):
        """加载默认配置"""
        self.config = {
            "database_schema": {
                "tables": {
                    "users": {
                        "columns": {
                            "id": "SERIAL PRIMARY KEY",
                            "name": "VARCHAR(100) NOT NULL",
                            "email": "VARCHAR(255) UNIQUE NOT NULL",
                            "age": "INTEGER",
                            "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                        }
                    },
                    "products": {
                        "columns": {
                            "id": "SERIAL PRIMARY KEY",
                            "name": "VARCHAR(200) NOT NULL",
                            "price": "DECIMAL(10,2) NOT NULL",
                            "category": "VARCHAR(100)",
                            "stock": "INTEGER DEFAULT 0",
                            "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                        }
                    },
                    "orders": {
                        "columns": {
                            "id": "SERIAL PRIMARY KEY",
                            "user_id": "INTEGER REFERENCES users(id)",
                            "product_id": "INTEGER REFERENCES products(id)",
                            "quantity": "INTEGER NOT NULL",
                            "total_price": "DECIMAL(10,2) NOT NULL",
                            "order_date": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
                            "status": "VARCHAR(50) DEFAULT 'pending'"
                        }
                    }
                }
            },
            "sql_rules": [
                "始终使用PostgreSQL语法",
                "表名和列名使用小写字母和下划线",
                "字符串值使用单引号包围",
                "日期时间使用TIMESTAMP类型",
                "避免使用SELECT *，明确指定列名",
                "使用LIMIT限制查询结果数量",
                "JOIN操作时明确指定ON条件",
                "使用参数化查询防止SQL注入"
            ],
            "version": "1.0"
        }
    
    def _check_connection(self) -> bool:
        """检查Ollama连接"""
        try:
            conn = http.client.HTTPConnection(self.base_url, timeout=min(10, self.timeout))
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            conn.close()
            return response.status == 200
        except:
            return False
    
    def generate_sql(self, natural_language: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """生成SQL语句"""
        start_time = time.time()
        
        try:
            if not self._check_connection():
                return {
                    "success": False,
                    "error_message": "无法连接到Ollama服务"
                }
            
            # 构建系统提示词
            system_prompt = self._build_system_prompt()
            
            # 构建用户提示词
            user_prompt = self._build_user_prompt(natural_language, context)
            
            # 调用Ollama API
            conn = http.client.HTTPConnection(self.base_url, timeout=self.timeout)
            payload = {
                "model": self.model,
                "prompt": f"{system_prompt}\n\n{user_prompt}",
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "top_p": self.top_p,
                    "max_tokens": self.max_tokens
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
            sql_text = response_data.get("response", "").strip()
            
            # 解析和验证SQL
            result = self._parse_sql_response(sql_text)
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
                "error_message": f"SQL生成失败: {str(e)}",
                "processing_time": processing_time
            }
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        schema_info = self._format_schema_info()
        rules = self.config.get("sql_rules", [])
        
        prompt_parts = [
            "你是一个专业的PostgreSQL SQL语句生成助手。请根据用户的自然语言描述生成符合PostgreSQL规范的SQL语句。",
            "",
            "数据库表结构：",
            schema_info,
            "",
            "SQL生成规则："
        ]
        
        for i, rule in enumerate(rules, 1):
            prompt_parts.append(f"{i}. {rule}")
        
        prompt_parts.extend([
            "",
            "请严格按照JSON格式返回结果，包含以下字段：",
            "{",
            '  "sql": "生成的SQL语句",',
            '  "explanation": "SQL语句说明",',
            '  "type": "SQL类型(SELECT/INSERT/UPDATE/DELETE/CREATE等)",',
            '  "tables": ["使用的表名列表"],',
            '  "parameters": {"参数说明"}',
            "}",
            "",
            "请只返回JSON，不要包含其他文字或代码块标记。"
        ])
        
        return "\n".join(prompt_parts)
    
    def _format_schema_info(self) -> str:
        """格式化数据库表结构信息"""
        schema = self.config.get("database_schema", {}).get("tables", {})
        schema_lines = []
        
        for table_name, table_info in schema.items():
            schema_lines.append(f"表名: {table_name}")
            columns = table_info.get("columns", {})
            for col_name, col_type in columns.items():
                schema_lines.append(f"  {col_name}: {col_type}")
            schema_lines.append("")
        
        return "\n".join(schema_lines)
    
    def _build_user_prompt(self, natural_language: str, context: Optional[Dict[str, Any]] = None) -> str:
        """构建用户提示词"""
        prompt = f"请为以下需求生成SQL语句：\n\n需求：{natural_language}"
        
        if context:
            prompt += f"\n\n上下文信息：{json.dumps(context, ensure_ascii=False)}"
        
        return prompt
    
    def _parse_sql_response(self, response_text: str) -> Dict[str, Any]:
        """解析SQL响应"""
        try:
            response_text = response_text.strip()
            
            # 移除markdown标记
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            elif response_text.startswith("```sql"):
                response_text = response_text.replace("```sql", "").replace("```", "").strip()
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()
            
            # 查找JSON部分
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx + 1:
                json_text = response_text[start_idx:end_idx]
                try:
                    result_dict = json.loads(json_text)
                    
                    # 验证SQL语句
                    sql = result_dict.get("sql", "")
                    validation_result = self._validate_sql(sql)
                    
                    return {
                        "sql": sql,
                        "explanation": result_dict.get("explanation", ""),
                        "type": result_dict.get("type", "UNKNOWN"),
                        "tables": result_dict.get("tables", []),
                        "parameters": result_dict.get("parameters", {}),
                        "validation": validation_result
                    }
                except json.JSONDecodeError:
                    # JSON解析失败，尝试提取纯SQL
                    pass
            
            # 尝试提取纯SQL语句
            sql = self._extract_sql_from_text(response_text)
            if sql:
                validation_result = self._validate_sql(sql)
                return {
                    "sql": sql,
                    "explanation": "从模型响应中提取的SQL语句",
                    "type": self._detect_sql_type(sql),
                    "tables": self._extract_tables_from_sql(sql),
                    "parameters": {},
                    "validation": validation_result
                }
            
            raise ValueError("未找到有效的SQL语句或JSON格式")
                
        except Exception as e:
            return {
                "sql": "",
                "explanation": f"响应解析失败: {str(e)}",
                "type": "ERROR",
                "tables": [],
                "parameters": {},
                "validation": {"valid": False, "errors": [str(e)]}
            }
    
    def _extract_sql_from_text(self, text: str) -> str:
        """从文本中提取SQL语句"""
        text = text.strip()
        
        # 查找SELECT/INSERT/UPDATE/DELETE/CREATE等关键字
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'ALTER', 'DROP']
        text_upper = text.upper()
        
        for keyword in sql_keywords:
            idx = text_upper.find(keyword)
            if idx != -1:
                # 提取从关键字开始到语句结束
                sql = text[idx:].strip()
                # 移除末尾的分号（如果有）
                if sql.endswith(';'):
                    sql = sql[:-1]
                return sql
        
        return ""
    
    def _detect_sql_type(self, sql: str) -> str:
        """检测SQL类型"""
        sql_upper = sql.upper().strip()
        if sql_upper.startswith('SELECT'):
            return 'SELECT'
        elif sql_upper.startswith('INSERT'):
            return 'INSERT'
        elif sql_upper.startswith('UPDATE'):
            return 'UPDATE'
        elif sql_upper.startswith('DELETE'):
            return 'DELETE'
        elif sql_upper.startswith('CREATE'):
            return 'CREATE'
        elif sql_upper.startswith('ALTER'):
            return 'ALTER'
        elif sql_upper.startswith('DROP'):
            return 'DROP'
        return 'UNKNOWN'
    
    def _extract_tables_from_sql(self, sql: str) -> list:
        """从SQL语句中提取表名"""
        tables = []
        sql_upper = sql.upper()
        
        # FROM 表名
        import re
        from_match = re.search(r'FROM\s+(\w+)', sql_upper)
        if from_match:
            tables.append(from_match.group(1).lower())
        
        # JOIN 表名
        join_matches = re.findall(r'JOIN\s+(\w+)', sql_upper)
        tables.extend([t.lower() for t in join_matches])
        
        # INTO 表名 (INSERT)
        into_match = re.search(r'INTO\s+(\w+)', sql_upper)
        if into_match:
            tables.append(into_match.group(1).lower())
        
        # UPDATE 表名
        update_match = re.search(r'UPDATE\s+(\w+)', sql_upper)
        if update_match:
            tables.append(update_match.group(1).lower())
        
        return list(set(tables))
    
    def _validate_sql(self, sql: str) -> Dict[str, Any]:
        """验证SQL语句"""
        if not sql:
            return {"valid": False, "errors": ["SQL语句为空"]}
        
        errors = []
        warnings = []
        
        # 基本语法检查
        sql_upper = sql.upper().strip()
        
        # 检查是否包含危险操作
        dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "ALTER"]
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                warnings.append(f"包含危险操作: {keyword}")
        
        # 检查SELECT * 
        if "SELECT *" in sql_upper:
            warnings.append("建议避免使用SELECT *")
        
        # 检查是否缺少WHERE条件的UPDATE/DELETE
        if sql_upper.startswith("UPDATE ") and "WHERE" not in sql_upper:
            errors.append("UPDATE操作必须包含WHERE条件")
        elif sql_upper.startswith("DELETE ") and "WHERE" not in sql_upper:
            warnings.append("DELETE操作建议包含WHERE条件以避免误删")
        
        # 检查PostgreSQL特定语法
        postgresql_functions = ["NOW()", "CURRENT_TIMESTAMP", "CURRENT_DATE"]
        has_postgresql_syntax = any(func in sql_upper for func in postgresql_functions)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "postgresql_syntax": has_postgresql_syntax
        }
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        print("🔄 SQL生成器配置已重新加载")


class SQLGeneratorHandler(BaseHTTPRequestHandler):
    """SQL生成HTTP请求处理器"""
    
    def __init__(self, *args, generator=None, **kwargs):
        self.generator = generator or SQLGenerator()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/":
            self._send_json_response({
                "service": "SQL生成智能体微服务",
                "version": "1.0.0",
                "status": "running",
                "model": self.generator.model,
                "description": "基于LLM的PostgreSQL SQL语句生成服务",
                "database": "PostgreSQL"
            })
        elif parsed_path.path == "/health":
            is_healthy = self.generator._check_connection()
            self._send_json_response({
                "status": "healthy" if is_healthy else "unhealthy",
                "ollama_connected": is_healthy,
                "model": self.generator.model,
                "version": "1.0.0",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
        elif parsed_path.path == "/schema":
            self._send_json_response({
                "schema": self.generator.config.get("database_schema", {}),
                "config_version": self.generator.config.get("version", "1.0")
            })
        elif parsed_path.path == "/rules":
            self._send_json_response({
                "rules": self.generator.config.get("sql_rules", []),
                "config_version": self.generator.config.get("version", "1.0")
            })
        else:
            self._send_error(404, "接口不存在")
    
    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/generate":
            try:
                # 读取请求体
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                
                # 尝试多种编码方式解码
                try:
                    request_data = json.loads(post_data.decode('utf-8'))
                except UnicodeDecodeError:
                    try:
                        request_data = json.loads(post_data.decode('latin-1'))
                    except UnicodeDecodeError:
                        request_data = json.loads(post_data.decode('ascii', errors='ignore'))
                
                natural_language = request_data.get('query', '')
                context = request_data.get('context', {})
                
                if not natural_language:
                    self._send_error(400, "缺少query参数")
                    return
                
                # 生成SQL
                result = self.generator.generate_sql(natural_language, context)
                
                self._send_json_response(result)
                
            except json.JSONDecodeError:
                self._send_error(400, "无效的JSON格式")
            except Exception as e:
                self._send_error(500, f"服务器错误: {str(e)}")
        
        elif parsed_path.path == "/validate":
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                
                sql = request_data.get('sql', '')
                validation = self.generator._validate_sql(sql)
                
                self._send_json_response({
                    "success": True,
                    "validation": validation
                })
                
            except Exception as e:
                self._send_error(500, f"验证失败: {str(e)}")
        
        elif parsed_path.path == "/reload":
            try:
                self.generator.reload_config()
                self._send_json_response({
                    "success": True,
                    "message": "SQL生成器配置重新加载成功",
                    "config_version": self.generator.config.get("version", "1.0")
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
        
        try:
            response_data = json.dumps(data, ensure_ascii=False, indent=2)
            self.wfile.write(response_data.encode('utf-8'))
        except (UnicodeEncodeError, TypeError) as e:
            # 回退方案：如果UTF-8编码失败，使用ASCII编码并转义非ASCII字符
            fallback_data = json.dumps(data, ensure_ascii=True, indent=2)
            self.wfile.write(fallback_data.encode('ascii'))
    
    def _send_error(self, status_code, message):
        """发送错误响应"""
        self._send_json_response({
            "success": False,
            "error_message": message
        }, status_code)
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")


def run_sql_generator_server(host="0.0.0.0", port=8004, **generator_kwargs):
    """
    启动SQL生成器服务器
    
    Args:
        host (str): 服务监听地址，默认从环境变量SQL_HOST获取
        port (int): 服务端口，默认从环境变量SQL_PORT获取
        **generator_kwargs: 传递给SQLGenerator的参数
    """
    # 从环境变量获取服务配置
    host = host or os.getenv('SQL_HOST', '0.0.0.0')
    port = port or int(os.getenv('SQL_PORT', '8004'))
    
    # 创建SQL生成器实例
    generator = SQLGenerator(**generator_kwargs)
    
    def handler(*args, **kwargs):
        return SQLGeneratorHandler(*args, generator=generator, **kwargs)
    
    server = HTTPServer((host, port), handler)
    
    print(f"🚀 SQL生成智能体微服务启动成功!")
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"🤖 模型: qwen3:8b")
    print(f"🗄️ 数据库: PostgreSQL")
    print(f"📚 API接口:")
    print(f"   GET  /           - 服务信息")
    print(f"   GET  /health     - 健康检查")
    print(f"   GET  /schema     - 数据库表结构")
    print(f"   GET  /rules      - SQL生成规则")
    print(f"   POST /generate   - 生成SQL语句")
    print(f"   POST /validate   - 验证SQL语句")
    print(f"   POST /reload     - 重新加载配置")
    print(f"🔧 测试命令:")
    print(f"   curl -X GET http://{host}:{port}/")
    print(f"   curl -X GET http://{host}:{port}/schema")
    print(f"   curl -X POST http://{host}:{port}/generate -H 'Content-Type: application/json' -d '{{\"query\":\"查询所有用户\"}}'")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 SQL生成器服务已停止")
        server.shutdown()


if __name__ == "__main__":
    import argparse
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='SQL生成智能体微服务')
    parser.add_argument('--host', type=str, default=None, help='服务监听地址 (环境变量: SQL_HOST)')
    parser.add_argument('--port', type=int, default=None, help='服务端口 (环境变量: SQL_PORT)')
    parser.add_argument('--ollama-url', type=str, default=None, help='Ollama服务地址 (环境变量: OLLAMA_BASE_URL)')
    parser.add_argument('--model', type=str, default=None, help='LLM模型名称 (环境变量: OLLAMA_MODEL)')
    parser.add_argument('--config', type=str, default=None, help='配置文件路径 (环境变量: SQL_CONFIG_PATH)')
    parser.add_argument('--timeout', type=int, default=None, help='Ollama请求超时时间 (环境变量: OLLAMA_TIMEOUT)')
    parser.add_argument('--max-tokens', type=int, default=None, help='最大生成令牌数 (环境变量: OLLAMA_MAX_TOKENS)')
    parser.add_argument('--temperature', type=float, default=None, help='生成温度参数 (环境变量: OLLAMA_TEMPERATURE)')
    parser.add_argument('--top-p', type=float, default=None, help='top_p参数 (环境变量: OLLAMA_TOP_P)')
    
    args = parser.parse_args()
    
    # 构建生成器参数
    generator_kwargs = {}
    if args.ollama_url:
        generator_kwargs['base_url'] = args.ollama_url
    if args.model:
        generator_kwargs['model'] = args.model
    if args.config:
        generator_kwargs['config_path'] = args.config
    if args.timeout:
        generator_kwargs['timeout'] = args.timeout
    if args.max_tokens:
        generator_kwargs['max_tokens'] = args.max_tokens
    if args.temperature:
        generator_kwargs['temperature'] = args.temperature
    if args.top_p:
        generator_kwargs['top_p'] = args.top_p
    
    print("🚀 启动SQL生成智能体微服务")
    print(f"📍 命令行参数: {vars(args)}")
    print(f"🌍 环境变量:")
    for env_var in ['SQL_HOST', 'SQL_PORT', 'OLLAMA_BASE_URL', 'OLLAMA_MODEL', 'SQL_CONFIG_PATH', 
                    'OLLAMA_TIMEOUT', 'OLLAMA_MAX_TOKENS', 'OLLAMA_TEMPERATURE', 'OLLAMA_TOP_P']:
        value = os.getenv(env_var)
        if value:
            print(f"   {env_var}={value}")
    
    # 启动服务
    run_sql_generator_server(host=args.host, port=args.port, **generator_kwargs)