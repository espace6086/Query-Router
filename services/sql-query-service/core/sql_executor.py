#!/usr/bin/env python3
"""
SQL执行器模块
整合自 sql-execution-service
"""

import json
import time
import os
import re
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, List, Any, Optional


class SQLExecutor:
    """SQL执行器"""
    
    def __init__(self, db_config: Dict[str, Any] = None, lazy_init: bool = True):
        """
        初始化SQL执行器
        
        Args:
            db_config: 数据库配置字典
            lazy_init: 是否延迟初始化（服务启动时不强制连接数据库）
        """
        self.db_config = db_config or self._get_default_db_config()
        self.connection_pool = []
        self.pool_size = 5
        self._initialized = False
        self._validate_config()
        
        print(f"🔧 SQL执行器配置:")
        print(f"   数据库: PostgreSQL")
        print(f"   主机: {self.db_config['host']}")
        print(f"   端口: {self.db_config['port']}")
        print(f"   数据库: {self.db_config['database']}")
        print(f"   用户: {self.db_config['user']}")
        print(f"   连接池大小: {self.pool_size}")
        
        if not lazy_init:
            self._init_connection_pool()
        else:
            print(f"⏳ SQL执行器延迟初始化模式（首次执行时连接数据库）")
    
    def _get_default_db_config(self) -> Dict[str, Any]:
        """获取默认数据库配置"""
        return {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', '5432')),
            'database': os.getenv('DB_NAME', 'postgres'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'postgres'),
            'sslmode': os.getenv('DB_SSLMODE', 'prefer'),
            'connect_timeout': int(os.getenv('DB_CONNECT_TIMEOUT', '10')),
            'application_name': 'sql-query-service'
        }
    
    def _validate_config(self):
        """验证数据库配置"""
        required_fields = ['host', 'port', 'database', 'user', 'password']
        for field in required_fields:
            if not self.db_config.get(field):
                raise ValueError(f"数据库配置缺少必要字段: {field}")
        
        if not isinstance(self.db_config['port'], int) or self.db_config['port'] <= 0:
            raise ValueError("数据库端口必须是正整数")
    
    def _init_connection_pool(self):
        """初始化连接池"""
        if self._initialized:
            return
            
        try:
            for i in range(self.pool_size):
                conn = self._create_connection()
                self.connection_pool.append(conn)
            self._initialized = True
            print(f"✅ 数据库连接池初始化成功 ({self.pool_size}个连接)")
        except Exception as e:
            print(f"❌ 数据库连接池初始化失败: {str(e)}")
            raise
    
    def _create_connection(self):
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
    
    def _get_connection(self):
        """从连接池获取连接"""
        # 延迟初始化：首次获取连接时初始化连接池
        if not self._initialized:
            try:
                self._init_connection_pool()
                self._initialized = True
            except Exception as e:
                print(f"⚠️ 数据库连接初始化失败: {str(e)}")
                raise
        
        if self.connection_pool:
            return self.connection_pool.pop()
        else:
            return self._create_connection()
    
    def _return_connection(self, conn):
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
        """
        执行SQL语句
        
        Args:
            sql_query: SQL查询语句
            params: 查询参数列表
            max_rows: 最大返回行数
            
        Returns:
            执行结果字典
        """
        start_time = time.time()
        conn = None
        
        try:
            conn = self._get_connection()
            
            # 验证SQL语句
            validation_result = self._validate_sql(sql_query)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error_message': f"SQL验证失败: {validation_result['error']}",
                    'execution_time': time.time() - start_time
                }
            
            with conn.cursor() as cursor:
                if params:
                    cursor.execute(sql_query, params)
                else:
                    cursor.execute(sql_query)
                
                sql_upper = sql_query.strip().upper()
                
                if sql_upper.startswith(('SELECT', 'WITH', 'SHOW', 'DESCRIBE', 'EXPLAIN')):
                    # 查询语句
                    rows = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    
                    # 限制返回行数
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
                'execution_time': time.time() - start_time
            }
        except Exception as e:
            if conn:
                conn.rollback()
            return {
                'success': False,
                'error_message': f"执行错误: {str(e)}",
                'execution_time': time.time() - start_time
            }
        finally:
            if conn:
                self._return_connection(conn)
    
    def _validate_sql(self, sql_query: str) -> Dict[str, Any]:
        """验证SQL语句安全性"""
        sql_upper = sql_query.strip().upper()
        
        dangerous_patterns = [
            'DROP DATABASE',
            'DROP SCHEMA',
            'TRUNCATE',
        ]
        
        warnings = []
        
        for pattern in dangerous_patterns:
            if pattern in sql_upper:
                return {
                    'valid': False,
                    'error': f"不允许执行{pattern}操作"
                }
        
        if 'DELETE FROM' in sql_upper or 'UPDATE' in sql_upper:
            warnings.append(f"包含数据修改操作，请谨慎执行")
        
        if 'UNION' in sql_upper and 'SELECT' in sql_upper:
            warnings.append("包含UNION操作，请注意SQL注入风险")
        
        if not sql_query.strip():
            return {
                'valid': False,
                'error': 'SQL语句不能为空'
            }
        
        return {
            'valid': True,
            'warnings': warnings
        }
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        conn = None
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT version()")
                version_info = cursor.fetchone()
                
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size(%s)) as size
                """, (self.db_config['database'],))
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
                self._return_connection(conn)
    
    def get_tables_info(self) -> Dict[str, Any]:
        """获取数据库表信息"""
        conn = None
        try:
            conn = self._get_connection()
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
                        cursor.execute(f"""
                            SELECT COUNT(*) as row_count 
                            FROM "{table_name}"
                        """)
                        row_count = cursor.fetchone()
                    except:
                        row_count = {'row_count': 0}
                    
                    cursor.execute(f"""
                        SELECT column_name, data_type, is_nullable, column_default
                        FROM information_schema.columns 
                        WHERE table_name = '{table_name}' 
                        AND table_schema = 'public'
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
                self._return_connection(conn)
    
    def close(self):
        """关闭所有连接"""
        for conn in self.connection_pool:
            try:
                conn.close()
            except:
                pass
        self.connection_pool.clear()
        print("🔒 数据库连接池已关闭")
