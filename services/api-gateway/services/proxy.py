"""
服务代理模块 - 处理请求转发
集成 Hooks 机制
"""

import time
import asyncio
import logging
from typing import Optional, Dict, Any, Callable
from datetime import datetime

import httpx
from fastapi import Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

from core.circuit_breaker import circuit_breaker_registry, CircuitBreakerOpenError
from core.retry import RetryPolicy, RetryPresets, RetryExhaustedError
from core.load_balancer import ServiceInstance
from core.hooks import hook_manager, HookContext, HookType
from services.registry import service_registry, RegisteredService
from models.schemas import GatewayResponse

logger = logging.getLogger(__name__)


class ServiceProxy:
    """
    服务代理
    
    负责:
    - 请求转发
    - 熔断保护
    - 重试机制
    - 负载均衡
    - 响应处理
    """
    
    def __init__(self):
        self._http_client: Optional[httpx.AsyncClient] = None
        self._retry_policy = RetryPolicy(RetryPresets.http_safe())
        self._request_stats: Dict[str, Any] = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "circuit_breaker_opens": 0,
            "retry_attempts": 0
        }
    
    async def _get_http_client(self) -> httpx.AsyncClient:
        """获取HTTP客户端"""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(
                timeout=60.0,
                limits=httpx.Limits(max_connections=100, max_keepalive_connections=20)
            )
        return self._http_client
    
    async def proxy_request(
        self,
        service_id: str,
        request: Request,
        path: str = "",
        timeout: float = 60.0,
        stream: bool = False
    ) -> Response:
        """
        代理请求到后端服务
        
        Args:
            service_id: 目标服务ID
            request: FastAPI请求对象
            path: 请求路径
            timeout: 超时时间
            stream: 是否流式响应
            
        Returns:
            响应对象
        """
        start_time = time.time()
        self._request_stats["total_requests"] += 1
        
        # 获取服务
        service = service_registry.get(service_id)
        if not service:
            self._request_stats["failed_requests"] += 1
            return JSONResponse(
                status_code=503,
                content={
                    "success": False,
                    "error": f"Service '{service_id}' not found",
                    "service": service_id
                }
            )
        
        if not service.config.enabled:
            self._request_stats["failed_requests"] += 1
            return JSONResponse(
                status_code=503,
                content={
                    "success": False,
                    "error": f"Service '{service_id}' is disabled",
                    "service": service_id
                }
            )
        
        # 获取熔断器
        breaker = None
        if service.config.circuit_breaker_enabled:
            breaker = circuit_breaker_registry.get_or_create(service_id)
        
        # 执行 Pre-Proxy Hook
        pre_context = HookContext(
            hook_type=HookType.PRE_PROXY,
            service_id=service_id,
            request=request,
            metadata={"path": path, "timeout": timeout}
        )
        should_continue = await hook_manager.execute(HookType.PRE_PROXY, pre_context)
        if not should_continue:
            return JSONResponse(
                status_code=403,
                content={"success": False, "error": "Request blocked by hook"}
            )
        
        try:
            # 执行代理调用
            if breaker:
                response = await breaker.call(
                    self._do_proxy,
                    service,
                    request,
                    path,
                    timeout,
                    stream
                )
            else:
                response = await self._do_proxy(
                    service, request, path, timeout, stream
                )
            
            # 记录成功
            service.total_requests += 1
            self._request_stats["successful_requests"] += 1
            
            # 添加网关响应头
            duration = (time.time() - start_time) * 1000
            if hasattr(response, 'headers'):
                response.headers["X-Gateway-Service"] = service_id
                response.headers["X-Gateway-Duration-Ms"] = str(round(duration, 2))
            
            # 执行 Post-Proxy Hook
            post_context = HookContext(
                hook_type=HookType.POST_PROXY,
                service_id=service_id,
                request=request,
                response=response,
                metadata={"duration_ms": duration}
            )
            await hook_manager.execute(HookType.POST_PROXY, post_context)
            
            return response
            
        except CircuitBreakerOpenError as e:
            self._request_stats["circuit_breaker_opens"] += 1
            service.failed_requests += 1
            
            # 执行熔断器打开 Hook
            circuit_context = HookContext(
                hook_type=HookType.ON_CIRCUIT_OPEN,
                service_id=service_id,
                error=e
            )
            await hook_manager.execute(HookType.ON_CIRCUIT_OPEN, circuit_context)
            
            return JSONResponse(
                status_code=503,
                content={
                    "success": False,
                    "error": f"Service '{service_id}' is temporarily unavailable (circuit breaker open)",
                    "service": service_id
                }
            )
            
        except RetryExhaustedError as e:
            logger.error(f"Retry exhausted for {service_id}: {e}")
            service.failed_requests += 1
            self._request_stats["failed_requests"] += 1
            return JSONResponse(
                status_code=502,
                content={
                    "success": False,
                    "error": f"Service '{service_id}' is unavailable after retries",
                    "service": service_id,
                    "details": str(e.last_exception)
                }
            )
            
        except Exception as e:
            logger.error(f"Proxy error for {service_id}: {e}")
            service.failed_requests += 1
            self._request_stats["failed_requests"] += 1
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": f"Internal gateway error: {str(e)}",
                    "service": service_id
                }
            )
    
    async def _do_proxy(
        self,
        service: RegisteredService,
        request: Request,
        path: str,
        timeout: float,
        stream: bool
    ) -> Response:
        """执行实际代理请求"""
        # 选择实例
        client_id = request.client.host if request.client else None
        instance = await service_registry.select_instance(
            service.config.service_id,
            client_id
        )
        
        if not instance:
            raise Exception(f"No healthy instance available for service '{service.config.service_id}'")
        
        # 构建目标URL
        target_url = f"{instance.url}{path}"
        if request.query_params:
            target_url += f"?{request.query_params}"
        
        # 准备请求头
        headers = dict(request.headers)
        headers.pop("host", None)  # 移除host头，让httpx自动设置
        headers["X-Forwarded-For"] = client_id or "unknown"
        headers["X-Gateway-Request-Id"] = f"{int(time.time() * 1000)}"
        
        # 读取请求体
        body = await request.body()
        
        # 记录请求开始
        instance.record_request_start()
        request_start = time.time()
        
        try:
            client = await self._get_http_client()
            
            if stream:
                # 流式响应
                return await self._proxy_stream(
                    client, request.method, target_url, headers, body, timeout
                )
            else:
                # 普通响应
                response = await client.request(
                    method=request.method,
                    url=target_url,
                    headers=headers,
                    content=body,
                    timeout=timeout
                )
                
                # 记录响应
                response_time = time.time() - request_start
                success = 200 <= response.status_code < 500
                instance.record_request_end(success, response_time)
                
                # 构建响应
                return Response(
                    content=response.content,
                    status_code=response.status_code,
                    headers=dict(response.headers)
                )
                
        except Exception as e:
            # 记录失败
            response_time = time.time() - request_start
            instance.record_request_end(False, response_time)
            raise
    
    async def _proxy_stream(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        headers: Dict[str, str],
        body: bytes,
        timeout: float
    ) -> StreamingResponse:
        """代理流式响应"""
        async def stream_generator():
            async with client.stream(
                method=method,
                url=url,
                headers=headers,
                content=body,
                timeout=timeout
            ) as response:
                async for chunk in response.aiter_raw():
                    yield chunk
        
        # 先发送请求获取响应头
        response = await client.request(
            method=method,
            url=url,
            headers=headers,
            content=body,
            timeout=timeout
        )
        
        return StreamingResponse(
            stream_generator(),
            status_code=response.status_code,
            media_type=response.headers.get("content-type", "application/octet-stream"),
            headers={
                k: v for k, v in response.headers.items()
                if k.lower() not in ["content-encoding", "transfer-encoding"]
            }
        )
    
    async def proxy_with_retry(
        self,
        service_id: str,
        request: Request,
        path: str = "",
        timeout: float = 60.0
    ) -> Response:
        """
        带重试的代理请求
        
        Args:
            service_id: 目标服务ID
            request: FastAPI请求对象
            path: 请求路径
            timeout: 超时时间
            
        Returns:
            响应对象
        """
        service = service_registry.get(service_id)
        if not service or not service.config.retry_enabled:
            # 不重试，直接代理
            return await self.proxy_request(service_id, request, path, timeout)
        
        # 使用重试策略
        async def do_request():
            return await self._do_proxy_request(service_id, request, path, timeout)
        
        try:
            return await self._retry_policy.execute(do_request)
        except RetryExhaustedError as e:
            self._request_stats["retry_attempts"] += e.attempts
            raise
    
    async def _do_proxy_request(
        self,
        service_id: str,
        request: Request,
        path: str,
        timeout: float
    ) -> Response:
        """执行代理请求(用于重试)"""
        response = await self.proxy_request(service_id, request, path, timeout)
        
        # 检查是否需要重试(5xx错误)
        if isinstance(response, JSONResponse):
            return response
        
        if response.status_code >= 500:
            raise Exception(f"Server error: {response.status_code}")
        
        return response
    
    def get_stats(self) -> Dict[str, Any]:
        """获取代理统计"""
        return self._request_stats.copy()
    
    async def close(self):
        """关闭代理"""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None


# 全局服务代理
service_proxy = ServiceProxy()
