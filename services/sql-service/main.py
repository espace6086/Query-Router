#!/usr/bin/env python3
"""
SQL服务启动入口 - 整合版
整合SQL生成和SQL执行功能
"""

import os
import sys
import argparse
from integrated_server import run_sql_service

def main():
    """SQL服务主函数"""
    parser = argparse.ArgumentParser(description='SQL服务 - 整合SQL生成和执行')
    parser.add_argument('--host', type=str, default=None, help='服务监听地址 (环境变量: SQL_HOST)')
    parser.add_argument('--port', type=int, default=None, help='服务端口 (环境变量: SQL_PORT)')
    parser.add_argument('--ollama-url', type=str, default=None, help='Ollama服务地址 (环境变量: OLLAMA_BASE_URL)')
    parser.add_argument('--model', type=str, default=None, help='LLM模型名称 (环境变量: OLLAMA_MODEL)')
    parser.add_argument('--config', type=str, default=None, help='SQL配置文件路径 (环境变量: SQL_CONFIG_PATH)')
    parser.add_argument('--db-host', type=str, default=None, help='数据库主机 (环境变量: DB_HOST)')
    parser.add_argument('--db-port', type=int, default=None, help='数据库端口 (环境变量: DB_PORT)')
    parser.add_argument('--db-name', type=str, default=None, help='数据库名称 (环境变量: DB_NAME)')
    parser.add_argument('--db-user', type=str, default=None, help='数据库用户 (环境变量: DB_USER)')
    parser.add_argument('--db-password', type=str, default=None, help='数据库密码 (环境变量: DB_PASSWORD)')
    
    args = parser.parse_args()
    
    # 从环境变量获取服务配置
    host = args.host or os.getenv('SQL_HOST', '0.0.0.0')
    port = args.port or int(os.getenv('SQL_PORT', '8004'))
    
    print("🚀 启动SQL服务")
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"🤖 模型: {args.model or os.getenv('OLLAMA_MODEL', 'sqlcoder:7b')}")
    print(f"🗄️ 数据库: {args.db_host or os.getenv('DB_HOST', 'localhost')}:{args.db_port or os.getenv('DB_PORT', '5432')}")
    
    # 构建服务参数
    service_kwargs = {}
    if args.ollama_url:
        service_kwargs['base_url'] = args.ollama_url
    if args.model:
        service_kwargs['model'] = args.model
    if args.config:
        service_kwargs['config_path'] = args.config
    
    # 数据库配置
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
    
    # 启动服务
    run_sql_service(host=host, port=port, **service_kwargs)

if __name__ == "__main__":
    main()
