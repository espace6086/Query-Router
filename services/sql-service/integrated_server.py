#!/usr/bin/env python3
"""
SQL服务 - 整合版
整合SQL生成和SQL执行功能
提供完整的SQL生成、验证、执行流程
"""

import json
import time
import http.client
import psycopg2
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import re
import os
from typing import Dict, List, Any, Optional
from psycopg2.extras import RealDictCursor


class SQLService:
    """SQL服务 - 整合SQL生成和执行"""
    
    def __init__(self, base_url=None, model=None, config_path=None, db_config=None, **kwargs):
        """
        初始化SQL服务
        
        Args:
            base_url: Ollama服务地址
            model: LLM模型名称
            config_path: SQL配置文件路径
            db_config: 数据库配置字典
        """
        # SQL生成配置
        self.base_url = base_url or os.getenv('OLLAMA_BASE_URL', 'localhost:11434')
        self.model = model or os.getenv('OLLAMA_MODEL', 'sqlcoder:7b')
        self.config_path = config_path or os.getenv('SQL_CONFIG_PATH', 'sql_config.json')
        
        self.timeout = kwargs.get('timeout', int(os.getenv('OLLAMA_TIMEOUT', '30')))
        self.max_tokens = kwargs.get('max_tokens', int(os.getenv('OLLAMA_MAX_TOKENS', '500')))
        self.temperature = kwargs.get('temperature', float(os.getenv('OLLAMA_TEMPERATURE', '0.1')))
        self.top_p = kwargs.get('top_p', float(os.getenv('OLLAMA_TOP_P', '0.9')))
        
        # 数据库配置
        self.db_config = db_config or self._get_default_db_config()
        self.connection_pool = []
        self.pool_size = 5
        self._db_initialized = False
        
        # 加载配置
        self._load_config()
        
        print(f"🔧 SQL服务配置:")
        print(f"   Ollama地址: {self.base_url}")
        print(f"   模型: {self.model}")
        print(f"   数据库: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
    
    def _get_default_db_config(self) -> Dict[str, Any]:
        """获取默认数据库配置 - 从配置文件或环境变量"""
        # 首先尝试从配置文件加载
        config_file = os.getenv('SQL_SERVICE_CONFIG', 'config.json')
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    db_config = config.get('database', {})
                    if db_config:
                        print(f"✅ 从配置文件加载数据库配置: {config_file}")
                        return {
                            'host': db_config.get('host', 'localhost'),
                            'port': db_config.get('port', 5432),
                            'database': db_config.get('database', 'postgres'),
                            'user': db_config.get('user', 'postgres'),
                            'password': db_config.get('password', 'postgres'),
                            'sslmode': db_config.get('sslmode', 'prefer'),
                            'connect_timeout': db_config.get('connect_timeout', 10),
                            'application_name': db_config.get('application_name', 'sql-service')
                        }
        except Exception as e:
            print(f"⚠️ 读取配置文件失败: {e}")
        
        # 使用硬编码的默认配置（PostgreSQL）
        print("✅ 使用默认PostgreSQL配置")
        return {
            'host': 'localhost',
            'port': 5432,
            'database': 'postgres',
            'user': 'postgres',
            'password': 'postgres',
            'sslmode': 'prefer',
            'connect_timeout': 10,
            'application_name': 'sql-service'
        }
    
    def _load_config(self):
        """加载SQL配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"✅ SQL配置加载成功: {self.config_path}")
        except FileNotFoundError:
            print(f"⚠️ 配置文件未找到，使用默认配置")
            self._load_default_config()
        except json.JSONDecodeError as e:
            print(f"❌ 配置文件格式错误: {str(e)}")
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
                    }
                }
            },
            "sql_rules": [
                "使用PostgreSQL语法",
                "避免使用SELECT *",
                "使用表别名提高可读性",
                "添加适当的注释"
            ],
            "version": "1.0"
        }
    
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
    
    # ========== SQL生成方法 ==========
    
    def generate_sql(self, natural_language: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """生成SQL语句"""
        start_time = time.time()
        
        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(natural_language, context)
            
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
        """格式化数据库表结构"""
        schema = self.config.get("database_schema", {}).get("tables", {})
        schema_lines = []
        
        for table_name, table_info in schema.items():
            schema_lines.append(f"表名: {table_name}")
            columns = table_info.get("columns", {})
            for col_name, col_type in columns.items():
                schema_lines.append(f"  {col_name}: {col_type}")
            schema_lines.append("")
        
        return "\n".join(schema_lines)
    
    def _build_user_prompt(self, natural_language: str, context: Optional[Dict] = None) -> str:
        """构建用户提示词"""
        prompt = f"请为以下需求生成SQL语句：\n\n需求：{natural_language}"
        if context:
            prompt += f"\n\n上下文信息：{json.dumps(context, ensure_ascii=False)}"
        return prompt
    
    def _parse_sql_response(self, response_text: str) -> Dict[str, Any]:
        """解析SQL响应"""
        try:
            response_text = response_text.strip()
            
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            elif response_text.startswith("```sql"):
                response_text = response_text.replace("```sql", "").replace("```", "").strip()
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()
            
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx + 1:
                json_text = response_text[start_idx:end_idx]
                try:
                    result_dict = json.loads(json_text)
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
                    pass
            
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
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'ALTER', 'DROP']
        text_upper = text.upper()
        
        for keyword in sql_keywords:
            idx = text_upper.find(keyword)
            if idx != -1:
                sql = text[idx:].strip()
                if sql.endswith(';'):
                    sql = sql[:-1]
                return sql
        return ""
    
    def _detect_sql_type(self, sql: str) -> str:
        """检测SQL类型"""
        sql_upper = sql.upper().strip()
        for keyword, sql_type in [
            ('SELECT', 'SELECT'), ('INSERT', 'INSERT'), ('UPDATE', 'UPDATE'),
            ('DELETE', 'DELETE'), ('CREATE', 'CREATE'), ('ALTER', 'ALTER'), ('DROP', 'DROP')
        ]:
            if sql_upper.startswith(keyword):
                return sql_type
        return 'UNKNOWN'
    
    def _extract_tables_from_sql(self, sql: str) -> list:
        """从SQL语句中提取表名"""
        tables = []
        sql_upper = sql.upper()
        
        patterns = [
            (r'FROM\s+(\w+)', 1),
            (r'JOIN\s+(\w+)', 1),
            (r'INTO\s+(\w+)', 1),
            (r'UPDATE\s+(\w+)', 1),
        ]
        
        for pattern, group in patterns:
            matches = re.findall(pattern, sql_upper)
            tables.extend([m.lower() if isinstance(m, str) else m[group-1].lower() for m in matches])
        
        return list(set(tables))
    
    def _validate_sql(self, sql: str) -> Dict[str, Any]:
        """验证SQL语句"""
        if not sql:
            return {"valid": False, "errors": ["SQL语句为空"]}
        
        errors = []
        warnings = []
        sql_upper = sql.upper().strip()
        
        dangerous_keywords = ["DROP DATABASE", "DROP SCHEMA", "TRUNCATE"]
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                return {"valid": False, "error": f"不允许执行{keyword}操作"}
        
        if "DELETE FROM" in sql_upper or "UPDATE" in sql_upper:
            warnings.append(f"包含数据修改操作，请谨慎执行")
        
        if "UNION" in sql_upper and "SELECT" in sql_upper:
            warnings.append("包含UNION操作，请注意SQL注入风险")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "postgresql_syntax": any(func in sql_upper for func in ["NOW()", "CURRENT_TIMESTAMP", "CURRENT_DATE"])
        }
    
    # ========== SQL执行方法 ==========
    
    def _init_db_connection_pool(self):
        """初始化数据库连接池"""
        if self._db_initialized:
            return
            
        try:
            for i in range(self.pool_size):
                conn = self._create_db_connection()
                self.connection_pool.append(conn)
            self._db_initialized = True
            print(f"✅ 数据库连接池初始化成功 ({self.pool_size}个连接)")
        except Exception as e:
            print(f"❌ 数据库连接池初始化失败: {str(e)}")
            raise
    
    def _create_db_connection(self):
        """创建数据库连接"""
        try:
            conn = psycopg2.connect(
                host=self.db_config['host'],
                port=self.db_config['port'],
                database=self.db_config['database'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                sslmode=self.db_config['sslmode'],
                connect_timeout=self.db_config['connect_timeout'],
                cursor_factory=RealDictCursor
            )
            return conn
        except Exception as e:
            raise Exception(f"数据库连接失败: {str(e)}")
    
    def _get_db_connection(self):
        """从连接池获取连接"""
        if not self._db_initialized:
            self._init_db_connection_pool()
        
        if self.connection_pool:
            return self.connection_pool.pop()
        else:
            return self._create_db_connection()
    
    def _return_db_connection(self, conn):
        """归还连接到连接池"""
        if len(self.connection_pool) < self.pool_size:
            try:
                if conn and not conn.closed:
                    conn.rollback()
                    self.connection_pool.append(conn)
                else:
                    conn.close()
            except:
                try:
                    conn.close()
                except:
                    pass
    
    def execute_sql(self, sql_query: str, params: List[Any] = None, max_rows: int = 100) -> Dict[str, Any]:
        """执行SQL语句 - 只要有SQL就执行，返回数据库错误或异常日志"""
        start_time = time.time()
        conn = None
        
        try:
            conn = self._get_db_connection()
            
            # 只进行基本的空值检查，不进行复杂的验证
            if not sql_query or not sql_query.strip():
                return {
                    'success': False,
                    'error_message': 'SQL语句为空',
                    'execution_time': time.time() - start_time
                }
            
            with conn.cursor() as cursor:
                if params:
                    cursor.execute(sql_query, params)
                else:
                    cursor.execute(sql_query)
                
                sql_upper = sql_query.strip().upper()
                
                if sql_upper.startswith(('SELECT', 'WITH', 'SHOW', 'DESCRIBE', 'EXPLAIN')):
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    rows_data = [dict(row) for row in rows[:max_rows]]
                    
                    result = {
                        'success': True,
                        'data': rows_data,
                        'columns': columns,
                        'row_count': len(rows_data),
                        'total_rows': len(rows),
                        'sql_type': 'SELECT',
                        'execution_time': time.time() - start_time
                    }
                
                elif sql_upper.startswith(('INSERT', 'UPDATE', 'DELETE')):
                    affected_rows = cursor.rowcount
                    conn.commit()
                    result = {
                        'success': True,
                        'affected_rows': affected_rows,
                        'sql_type': sql_upper.split()[0],
                        'execution_time': time.time() - start_time
                    }
                
                elif sql_upper.startswith(('CREATE', 'DROP', 'ALTER', 'TRUNCATE')):
                    conn.commit()
                    result = {
                        'success': True,
                        'sql_type': 'DDL',
                        'message': 'DDL语句执行成功',
                        'execution_time': time.time() - start_time
                    }
                
                else:
                    conn.commit()
                    result = {
                        'success': True,
                        'sql_type': 'OTHER',
                        'message': 'SQL语句执行成功',
                        'execution_time': time.time() - start_time
                    }
            
            return result
            
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            return {
                'success': False,
                'error_message': f"数据库错误: {str(e)}",
                'error_code': getattr(e, 'pgcode', None),
                'error_detail': str(e),
                'execution_time': time.time() - start_time
            }
        except Exception as e:
            if conn:
                conn.rollback()
            return {
                'success': False,
                'error_message': f"执行错误: {str(e)}",
                'error_detail': str(e),
                'execution_time': time.time() - start_time
            }
        finally:
            if conn:
                self._return_db_connection(conn)
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        conn = None
        try:
            conn = self._get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT version()")
                version_info = cursor.fetchone()
                
                cursor.execute("SELECT pg_size_pretty(pg_database_size(%s)) as size", (self.db_config['database'],))
                size_info = cursor.fetchone()
                
                cursor.execute("SELECT count(*) as connection_count FROM pg_stat_activity")
                connection_info = cursor.fetchone()
                
                return {
                    'success': True,
                    'database': self.db_config['database'],
                    'host': self.db_config['host'],
                    'port': self.db_config['port'],
                    'version': version_info['version'] if version_info else 'Unknown',
                    'size': size_info['size'] if size_info else 'Unknown',
                    'active_connections': connection_info['connection_count'] if connection_info else 0,
                    'pool_size': self.pool_size,
                    'available_connections': len(self.connection_pool)
                }
        except Exception as e:
            return {
                'success': False,
                'error_message': f"获取数据库信息失败: {str(e)}"
            }
        finally:
            if conn:
                self._return_db_connection(conn)
    
    def get_tables_info(self) -> Dict[str, Any]:
        """获取数据库表信息"""
        conn = None
        try:
            conn = self._get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT table_name, table_type 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                """)
                tables = cursor.fetchall()
                
                tables_info = []
                for table in tables:
                    table_name = table['table_name']
                    
                    try:
                        cursor.execute(f'SELECT COUNT(*) as row_count FROM "{table_name}"')
                        row_count = cursor.fetchone()
                    except:
                        row_count = {'row_count': 0}
                    
                    cursor.execute(f"""
                        SELECT column_name, data_type, is_nullable, column_default
                        FROM information_schema.columns 
                        WHERE table_name = '{table_name}' AND table_schema = 'public'
                        ORDER BY ordinal_position
                    """)
                    columns = cursor.fetchall()
                    
                    tables_info.append({
                        'table_name': table_name,
                        'table_type': table['table_type'],
                        'row_count': row_count['row_count'] if row_count else 0,
                        'columns': [dict(col) for col in columns]
                    })
                
                return {
                    'success': True,
                    'tables': tables_info,
                    'total_tables': len(tables_info)
                }
        except Exception as e:
            return {
                'success': False,
                'error_message': f"获取表信息失败: {str(e)}"
            }
        finally:
            if conn:
                self._return_db_connection(conn)
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        print("🔄 SQL配置已重新加载")


class SQLServiceHandler(BaseHTTPRequestHandler):
    """SQL服务HTTP请求处理器"""
    
    def __init__(self, *args, service=None, **kwargs):
        self.service = service or SQLService()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/":
            db_info = self.service.get_database_info()
            self._send_json_response({
                "service": "SQL服务",
                "version": "2.0.0",
                "status": "running",
                "model": self.service.model,
                "database": {
                    "connected": db_info.get('success', False),
                    "host": self.service.db_config['host'],
                    "port": self.service.db_config['port'],
                    "name": self.service.db_config['database']
                },
                "description": "整合SQL生成和执行的统一服务"
            })
        
        elif parsed_path.path == "/health":
            ollama_healthy = self.service._check_connection()
            db_info = self.service.get_database_info()
            self._send_json_response({
                "status": "healthy" if ollama_healthy else "degraded",
                "ollama_connected": ollama_healthy,
                "database_connected": db_info.get('success', False),
                "model": self.service.model,
                "version": "2.0.0",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        elif parsed_path.path == "/schema":
            self._send_json_response({
                "schema": self.service.config.get("database_schema", {}),
                "config_version": self.service.config.get("version", "1.0")
            })
        
        elif parsed_path.path == "/rules":
            self._send_json_response({
                "rules": self.service.config.get("sql_rules", []),
                "config_version": self.service.config.get("version", "1.0")
            })
        
        elif parsed_path.path == "/database/info":
            result = self.service.get_database_info()
            self._send_json_response(result)
        
        elif parsed_path.path == "/database/tables":
            result = self.service.get_tables_info()
            self._send_json_response(result)
        
        else:
            self._send_error(404, "接口不存在")
    
    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == "/generate":
            self._handle_generate()
        elif parsed_path.path == "/execute":
            self._handle_execute()
        elif parsed_path.path == "/execute/batch":
            self._handle_execute_batch()
        elif parsed_path.path == "/query":
            self._handle_full_query()
        elif parsed_path.path == "/validate":
            self._handle_validate()
        elif parsed_path.path == "/reload":
            self._handle_reload()
        else:
            self._send_error(404, "接口不存在")
    
    def _handle_generate(self):
        """处理SQL生成请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            natural_language = request_data.get('query', '')
            context = request_data.get('context', {})
            
            if not natural_language:
                self._send_error(400, "缺少query参数")
                return
            
            result = self.service.generate_sql(natural_language, context)
            self._send_json_response(result)
            
        except json.JSONDecodeError:
            self._send_error(400, "无效的JSON格式")
        except Exception as e:
            self._send_error(500, f"服务器错误: {str(e)}")
    
    def _handle_execute(self):
        """处理SQL执行请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            sql_query = request_data.get('sql', '')
            params = request_data.get('params', [])
            max_rows = request_data.get('max_rows', 100)
            
            if not sql_query:
                self._send_error(400, "缺少sql参数")
                return
            
            result = self.service.execute_sql(sql_query, params, max_rows)
            self._send_json_response(result)
            
        except json.JSONDecodeError:
            self._send_error(400, "无效的JSON格式")
        except Exception as e:
            self._send_error(500, f"服务器错误: {str(e)}")
    
    def _handle_execute_batch(self):
        """处理批量SQL执行请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            queries = request_data.get('queries', [])
            results = []
            
            for i, query_info in enumerate(queries):
                sql = query_info.get('sql', '')
                params = query_info.get('params', [])
                max_rows = query_info.get('max_rows', 100)
                
                if not sql:
                    results.append({'index': i, 'success': False, 'error_message': '缺少sql参数'})
                    continue
                
                result = self.service.execute_sql(sql, params, max_rows)
                result['index'] = i
                results.append(result)
            
            self._send_json_response({
                'success': True,
                'results': results,
                'total_queries': len(queries),
                'successful_queries': sum(1 for r in results if r.get('success'))
            })
            
        except json.JSONDecodeError:
            self._send_error(400, "无效的JSON格式")
        except Exception as e:
            self._send_error(500, f"服务器错误: {str(e)}")
    
    def _handle_full_query(self):
        """处理完整查询流程（生成+执行）"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            natural_language = request_data.get('query', '')
            context = request_data.get('context', {})
            execute_sql = request_data.get('execute_sql', True)
            max_rows = request_data.get('max_rows', 100)
            
            if not natural_language:
                self._send_error(400, "缺少query参数")
                return
            
            # 第一步：生成SQL
            generate_result = self.service.generate_sql(natural_language, context)
            
            if not generate_result.get('success'):
                self._send_json_response({
                    'success': False,
                    'query': natural_language,
                    'error': generate_result.get('error_message', 'SQL生成失败'),
                    'stage': 'generation'
                })
                return
            
            sql = generate_result.get('result', {}).get('sql', '')
            
            # 第二步：执行SQL（如果需要）
            execution_result = None
            if execute_sql and sql:
                execution_result = self.service.execute_sql(sql, max_rows=max_rows)
            
            self._send_json_response({
                'success': True,
                'query': natural_language,
                'sql': sql,
                'generation_result': generate_result,
                'execution_result': execution_result,
                'sql_executed': execute_sql
            })
            
        except json.JSONDecodeError:
            self._send_error(400, "无效的JSON格式")
        except Exception as e:
            self._send_error(500, f"服务器错误: {str(e)}")
    
    def _handle_validate(self):
        """处理SQL验证请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            sql = request_data.get('sql', '')
            validation = self.service._validate_sql(sql)
            
            self._send_json_response({
                "success": True,
                "validation": validation
            })
            
        except Exception as e:
            self._send_error(500, f"验证失败: {str(e)}")
    
    def _handle_reload(self):
        """处理配置重载请求"""
        try:
            self.service.reload_config()
            self._send_json_response({
                "success": True,
                "message": "配置重新加载成功",
                "config_version": self.service.config.get("version", "1.0")
            })
        except Exception as e:
            self._send_error(500, f"重新加载配置失败: {str(e)}")
    
    def _send_json_response(self, data, status_code=200):
        """发送JSON响应"""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        try:
            response_data = json.dumps(data, ensure_ascii=False, indent=2)
            self.wfile.write(response_data.encode('utf-8'))
        except (UnicodeEncodeError, TypeError):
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


def run_sql_service(host="0.0.0.0", port=8004, **service_kwargs):
    """启动SQL服务"""
    host = host or os.getenv('SQL_HOST', '0.0.0.0')
    port = port or int(os.getenv('SQL_PORT', '8004'))
    
    service = SQLService(**service_kwargs)
    
    def handler(*args, **kwargs):
        return SQLServiceHandler(*args, service=service, **kwargs)
    
    server = HTTPServer((host, port), handler)
    
    print(f"🚀 SQL服务启动成功!")
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"🤖 模型: {service.model}")
    print(f"🗄️ 数据库: {service.db_config['host']}:{service.db_config['port']}/{service.db_config['database']}")
    print(f"📚 API接口:")
    print(f"   GET  /                 - 服务信息")
    print(f"   GET  /health           - 健康检查")
    print(f"   GET  /schema           - 数据库表结构")
    print(f"   GET  /rules            - SQL生成规则")
    print(f"   GET  /database/info    - 数据库信息")
    print(f"   GET  /database/tables  - 表信息")
    print(f"   POST /generate         - 生成SQL语句")
    print(f"   POST /execute          - 执行SQL语句")
    print(f"   POST /execute/batch    - 批量执行SQL")
    print(f"   POST /query            - 完整流程（生成+执行）")
    print(f"   POST /validate         - 验证SQL语句")
    print(f"   POST /reload           - 重新加载配置")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 SQL服务已停止")
        server.shutdown()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='SQL服务 - 整合SQL生成和执行')
    parser.add_argument('--host', type=str, default=None, help='服务监听地址')
    parser.add_argument('--port', type=int, default=None, help='服务端口')
    parser.add_argument('--ollama-url', type=str, default=None, help='Ollama服务地址')
    parser.add_argument('--model', type=str, default=None, help='LLM模型名称')
    parser.add_argument('--config', type=str, default=None, help='SQL配置文件路径')
    parser.add_argument('--db-host', type=str, default=None, help='数据库主机')
    parser.add_argument('--db-port', type=int, default=None, help='数据库端口')
    parser.add_argument('--db-name', type=str, default=None, help='数据库名称')
    parser.add_argument('--db-user', type=str, default=None, help='数据库用户')
    parser.add_argument('--db-password', type=str, default=None, help='数据库密码')
    
    args = parser.parse_args()
    
    service_kwargs = {}
    if args.ollama_url:
        service_kwargs['base_url'] = args.ollama_url
    if args.model:
        service_kwargs['model'] = args.model
    if args.config:
        service_kwargs['config_path'] = args.config
    
    db_config = {}
    if args.db_host:
        db_config['host'] = args.db_host
    if args.db_port:
        db_config['port'] = args.db_port
    if args.db_name:
        db_config['database'] = args.db_name
    if args.db_user:
        db_config['user'] = args.db_user
    if args.db_password:
        db_config['password'] = args.db_password
    
    if db_config:
        service_kwargs['db_config'] = db_config
    
    run_sql_service(host=args.host, port=args.port, **service_kwargs)
