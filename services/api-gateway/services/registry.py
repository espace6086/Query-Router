"""
服务注册与发现模块
"""

import asyncio
import time
import logging
from typing import Dict, Optional, List, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import httpx

from core.circuit_breaker import circuit_breaker_registry, CircuitBreakerConfig
from core.retry import RetryPolicy, RetryPresets
from core.load_balancer import LoadBalancer, LoadBalanceStrategy, ServiceInstance
from models.schemas import RouteConfig, HealthStatus

logger = logging.getLogger(__name__)


@dataclass
class ServiceEndpoint:
    """服务端点"""
    path: str
    methods: List[str] = field(default_factory=lambda: ["GET", "POST"])
    description: str = ""
    requires_auth: bool = False


@dataclass
class RegisteredService:
    """已注册的服务"""
    config: RouteConfig
    endpoints: List[ServiceEndpoint] = field(default_factory=list)
    instances: List[ServiceInstance] = field(default_factory=list)
    load_balancer: Optional[LoadBalancer] = None
    health_status: str = "unknown"
    last_health_check: Optional[datetime] = None
    fail_count: int = 0
    total_requests: int = 0
    failed_requests: int = 0
    avg_response_time: float = 0.0
    
    def __post_init__(self):
        if self.load_balancer is None:
            strategy = LoadBalanceStrategy(self.config.load_balance_strategy)
            self.load_balancer = LoadBalancer(
                service_name=self.config.service_id,
                strategy=strategy
            )


class ServiceRegistry:
    """
    服务注册表
    
    管理服务注册、发现、健康检查和负载均衡
    """
    
    def __init__(
        self,
        health_check_interval: int = 30,
        max_fail_count: int = 3
    ):
        self._services: Dict[str, RegisteredService] = {}
        self._health_check_interval = health_check_interval
        self._max_fail_count = max_fail_count
        self._health_check_task: Optional[asyncio.Task] = None
        self._running = False
        self._http_client: Optional[httpx.AsyncClient] = None
        
        # 重试策略
        self._retry_policy = RetryPolicy(RetryPresets.http_safe())
    
    async def _get_http_client(self) -> httpx.AsyncClient:
        """获取HTTP客户端"""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=10.0)
        return self._http_client
    
    def register(self, config: RouteConfig) -> RegisteredService:
        """
        注册服务
        
        Args:
            config: 路由配置
            
        Returns:
            注册的服务
        """
        service = RegisteredService(config=config)
        
        # 解析URL添加实例
        # 支持多个实例，用逗号分隔
        urls = config.url.split(",")
        for i, url in enumerate(urls):
            url = url.strip()
            # 解析 host 和 port
            import urllib.parse
            parsed = urllib.parse.urlparse(url)
            host = parsed.hostname or "localhost"
            port = parsed.port or 80
            
            instance = ServiceInstance(
                id=f"{config.service_id}-{i}",
                host=host,
                port=port,
                weight=1
            )
            service.instances.append(instance)
            service.load_balancer.add_instance(instance)
        
        self._services[config.service_id] = service
        logger.info(f"Service registered: {config.service_id} at {config.url}")
        return service
    
    def unregister(self, service_id: str) -> bool:
        """注销服务"""
        if service_id in self._services:
            del self._services[service_id]
            logger.info(f"Service unregistered: {service_id}")
            return True
        return False
    
    def get(self, service_id: str) -> Optional[RegisteredService]:
        """获取服务"""
        return self._services.get(service_id)
    
    def get_enabled_services(self) -> Dict[str, RegisteredService]:
        """获取启用的服务"""
        return {
            sid: svc for sid, svc in self._services.items()
            if svc.config.enabled
        }
    
    def list_services(self) -> List[str]:
        """列出所有服务ID"""
        return list(self._services.keys())
    
    async def select_instance(
        self,
        service_id: str,
        client_id: Optional[str] = None
    ) -> Optional[ServiceInstance]:
        """
        选择服务实例
        
        Args:
            service_id: 服务ID
            client_id: 客户端ID(用于一致性哈希)
            
        Returns:
            选中的实例，如果没有可用实例返回None
        """
        service = self._services.get(service_id)
        if not service or not service.config.enabled:
            return None
        
        return service.load_balancer.select(client_id)
    
    async def start_health_check(self):
        """启动健康检查"""
        self._running = True
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        logger.info("Health check started")
    
    async def stop_health_check(self):
        """停止健康检查"""
        self._running = False
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
        
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None
        
        logger.info("Health check stopped")
    
    async def _health_check_loop(self):
        """健康检查循环"""
        while self._running:
            try:
                await self._check_all_services()
                await asyncio.sleep(self._health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check loop error: {e}")
                await asyncio.sleep(self._health_check_interval)
    
    async def _check_all_services(self):
        """检查所有服务"""
        tasks = []
        for service_id in self._services:
            tasks.append(self._check_service(service_id))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _check_service(self, service_id: str):
        """检查单个服务"""
        service = self._services.get(service_id)
        if not service:
            return
        
        for instance in service.instances:
            try:
                start_time = time.time()
                is_healthy = await self._check_instance_health(instance, service.config.health_check_path)
                response_time = (time.time() - start_time) * 1000
                
                instance.mark_healthy(is_healthy)
                
                if is_healthy:
                    instance.record_request_end(True, response_time)
                else:
                    instance.record_request_end(False, response_time)
                
            except Exception as e:
                logger.warning(f"Health check failed for {instance.url}: {e}")
                instance.mark_healthy(False)
        
        # 更新服务整体健康状态
        healthy_count = sum(1 for inst in service.instances if inst.healthy)
        if healthy_count == 0:
            service.health_status = "unhealthy"
            service.fail_count += 1
        else:
            service.health_status = "healthy"
            service.fail_count = 0
        
        service.last_health_check = datetime.now()
    
    async def _check_instance_health(
        self,
        instance: ServiceInstance,
        health_path: str
    ) -> bool:
        """检查实例健康状态"""
        try:
            client = await self._get_http_client()
            url = f"{instance.url}{health_path}"
            
            response = await client.get(url, timeout=5.0)
            return response.status_code == 200
            
        except Exception as e:
            logger.debug(f"Health check error for {instance.url}: {e}")
            return False
    
    async def health_check(self, service_id: str) -> HealthStatus:
        """执行健康检查"""
        service = self._services.get(service_id)
        if not service:
            return HealthStatus(
                status="unknown",
                service=service_id,
                error="Service not found"
            )
        
        await self._check_service(service_id)
        
        healthy_instances = [inst for inst in service.instances if inst.healthy]
        
        return HealthStatus(
            status="healthy" if len(healthy_instances) > 0 else "unhealthy",
            service=service_id,
            response_time=service.avg_response_time,
            last_check=service.last_health_check
        )
    
    async def health_check_all(self) -> Dict[str, HealthStatus]:
        """检查所有服务健康状态"""
        results = {}
        for service_id in self._services:
            results[service_id] = await self.health_check(service_id)
        return results
    
    def get_service_stats(self, service_id: str) -> Optional[Dict[str, Any]]:
        """获取服务统计"""
        service = self._services.get(service_id)
        if not service:
            return None
        
        return {
            "service_id": service_id,
            "name": service.config.name,
            "url": service.config.url,
            "enabled": service.config.enabled,
            "health_status": service.health_status,
            "last_health_check": service.last_health_check,
            "fail_count": service.fail_count,
            "total_requests": service.total_requests,
            "failed_requests": service.failed_requests,
            "success_rate": (
                (service.total_requests - service.failed_requests) / service.total_requests
                if service.total_requests > 0 else 1.0
            ),
            "load_balancer": service.load_balancer.get_stats(),
            "circuit_breaker": circuit_breaker_registry.get(service_id)
        }
    
    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有服务统计"""
        return {
            service_id: self.get_service_stats(service_id)
            for service_id in self._services
        }


# 全局服务注册表
service_registry = ServiceRegistry()
