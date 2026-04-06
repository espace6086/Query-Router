"""
限流中间件 - 基于令牌桶的限流
"""

import time
import asyncio
from typing import Dict, Optional
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class RateLimiter:
    """
    基于滑动窗口的限流器
    
    支持:
    - 按客户端IP限流
    - 按API Key限流
    - 按路径限流
    """
    
    def __init__(
        self,
        max_requests: int = 100,
        window: int = 60,
        key_prefix: str = ""
    ):
        self.max_requests = max_requests
        self.window = window
        self.key_prefix = key_prefix
        self._requests: Dict[str, list] = defaultdict(list)
        self._lock = asyncio.Lock()
    
    def _get_key(self, request: Request) -> str:
        """获取限流键"""
        # 优先使用API Key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"{self.key_prefix}api_key:{api_key}"
        
        # 其次使用客户端IP
        client_ip = request.client.host if request.client else "unknown"
        return f"{self.key_prefix}ip:{client_ip}"
    
    async def is_allowed(self, request: Request) -> bool:
        """检查是否允许请求"""
        key = self._get_key(request)
        
        async with self._lock:
            now = time.time()
            
            # 清理过期的请求记录
            self._requests[key] = [
                req_time for req_time in self._requests[key]
                if now - req_time < self.window
            ]
            
            # 检查是否超过限制
            if len(self._requests[key]) >= self.max_requests:
                return False
            
            # 记录本次请求
            self._requests[key].append(now)
            return True
    
    def get_remaining(self, request: Request) -> int:
        """获取剩余请求次数"""
        key = self._get_key(request)
        now = time.time()
        
        valid_requests = [
            req_time for req_time in self._requests[key]
            if now - req_time < self.window
        ]
        
        return max(0, self.max_requests - len(valid_requests))
    
    def get_reset_time(self, request: Request) -> int:
        """获取限流重置时间"""
        key = self._get_key(request)
        
        if not self._requests[key]:
            return 0
        
        oldest = min(self._requests[key])
        reset_at = oldest + self.window
        remaining = int(reset_at - time.time())
        
        return max(0, remaining)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """限流中间件"""
    
    def __init__(
        self,
        app: ASGIApp,
        max_requests: int = 100,
        window: int = 60,
        exclude_paths: Optional[list] = None
    ):
        super().__init__(app)
        self.limiter = RateLimiter(max_requests, window)
        self.exclude_paths = exclude_paths or ["/health", "/metrics"]
    
    async def dispatch(self, request: Request, call_next):
        # 检查是否在排除路径中
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)
        
        # 检查限流
        if not await self.limiter.is_allowed(request):
            reset_time = self.limiter.get_reset_time(request)
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Too Many Requests",
                    "message": f"Rate limit exceeded. Try again in {reset_time} seconds.",
                    "retry_after": reset_time
                },
                headers={
                    "Retry-After": str(reset_time)
                }
            )
        
        # 处理请求
        response = await call_next(request)
        
        # 添加限流响应头
        remaining = self.limiter.get_remaining(request)
        response.headers["X-RateLimit-Limit"] = str(self.limiter.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Window"] = str(self.limiter.window)
        
        return response


class PathRateLimiter:
    """按路径限流器"""
    
    def __init__(self):
        self._limiters: Dict[str, RateLimiter] = {}
    
    def add_limiter(
        self,
        path_prefix: str,
        max_requests: int,
        window: int
    ):
        """为路径添加限流器"""
        self._limiters[path_prefix] = RateLimiter(
            max_requests=max_requests,
            window=window,
            key_prefix=path_prefix
        )
    
    async def check(self, request: Request) -> Optional[JSONResponse]:
        """检查路径限流"""
        for path_prefix, limiter in self._limiters.items():
            if request.url.path.startswith(path_prefix):
                if not await limiter.is_allowed(request):
                    reset_time = limiter.get_reset_time(request)
                    return JSONResponse(
                        status_code=429,
                        content={
                            "error": "Too Many Requests",
                            "message": f"Rate limit exceeded for {path_prefix}",
                            "retry_after": reset_time
                        },
                        headers={"Retry-After": str(reset_time)}
                    )
        return None
