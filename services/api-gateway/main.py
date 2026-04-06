#!/usr/bin/env python3
"""
API Gateway 入口文件
兼容旧版启动方式，实际逻辑在 app/main.py
"""

import sys
import os

# 确保可以导入 app 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.config import get_settings

if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           Query Router API Gateway v{settings.app_version}              ║
╠══════════════════════════════════════════════════════════════╣
║  新特性:                                                      ║
║  ✅ 熔断器 (Circuit Breaker)                                  ║
║  ✅ 智能重试 (Retry with Exponential Backoff)                 ║
║  ✅ 负载均衡 (Load Balancer)                                  ║
║  ✅ 本地缓存 (Local Cache)                                    ║
║  ✅ 结构化日志 (Structured Logging)                           ║
║  ✅ 请求限流 (Rate Limiting)                                  ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        workers=settings.workers,
        log_level=settings.log_level.lower()
    )
