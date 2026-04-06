#!/usr/bin/env python3
"""
Web前端微服务 - 智能查询系统前端
提供静态文件服务和API代理
"""

import os
import sys
import argparse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import json
import http.client


class CORSRequestHandler(SimpleHTTPRequestHandler):
    """支持CORS的请求处理器"""
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{self.log_date_time_string()}] {args[0]}")


class APIHandler(CORSRequestHandler):
    """API请求处理器"""
    
    def __init__(self, *args, **kwargs):
        self.api_routes = {
            '/api/health': self.handle_health,
            '/api/query': self.handle_query,
        }
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path in self.api_routes:
            self.api_routes[parsed_path.path]()
        else:
            # 静态文件服务
            super().do_GET()
    
    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path in self.api_routes:
            self.api_routes[parsed_path.path]()
        else:
            self.send_error(404, "Not Found")
    
    def handle_health(self):
        """健康检查接口"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        response = {
            "status": "healthy",
            "service": "web-frontend",
            "version": "1.0.0"
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_query(self):
        """查询接口 - 代理到后端服务"""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            request_data = json.loads(post_data.decode())
            query = request_data.get('query', '')
            
            # 这里可以添加完整的流程处理逻辑
            # 目前前端直接调用各个服务
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response = {
                "success": True,
                "message": "Query received",
                "query": query
            }
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response = {
                "success": False,
                "error": str(e)
            }
            self.wfile.write(json.dumps(response).encode())


def run_server(host='0.0.0.0', port=8080):
    """启动Web服务器"""
    
    # 切换到静态文件目录
    web_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(web_dir)
    
    server = HTTPServer((host, port), APIHandler)
    
    print("=" * 70)
    print("🌐 Web前端微服务启动成功!")
    print("=" * 70)
    print(f"📍 服务地址: http://{host}:{port}")
    print(f"📁 静态文件目录: {web_dir}")
    print(f"🔗 意图识别服务: http://localhost:8002")
    print(f"🔗 SQL生成服务: http://localhost:8004")
    print(f"🔗 SQL执行服务: http://localhost:8006")
    print("=" * 70)
    print("\n可用端点:")
    print(f"   GET  /              - 首页")
    print(f"   GET  /api/health    - 健康检查")
    print(f"   POST /api/query     - 查询接口")
    print("\n按 Ctrl+C 停止服务\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 服务已停止")
        server.shutdown()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Web前端微服务')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='服务监听地址')
    parser.add_argument('--port', type=int, default=8080, help='服务端口')
    
    args = parser.parse_args()
    
    run_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
