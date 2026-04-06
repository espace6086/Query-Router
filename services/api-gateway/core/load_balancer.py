"""
负载均衡模块 - 支持多种负载均衡策略
"""

import random
import hashlib
from enum import Enum
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import asyncio


class LoadBalanceStrategy(Enum):
    """负载均衡策略"""
    ROUND_ROBIN = "round_robin"           # 轮询
    RANDOM = "random"                     # 随机
    LEAST_CONNECTIONS = "least_connections"  # 最少连接
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"  # 加权轮询
    IP_HASH = "ip_hash"                   # IP 哈希
    LEAST_RESPONSE_TIME = "least_response_time"  # 最小响应时间


@dataclass
class ServiceInstance:
    """服务实例"""
    id: str                               # 实例ID
    host: str                             # 主机地址
    port: int                             # 端口
    weight: int = 1                       # 权重
    healthy: bool = True                  # 健康状态
    connection_count: int = 0             # 当前连接数
    total_requests: int = 0               # 总请求数
    failed_requests: int = 0              # 失败请求数
    total_response_time: float = 0.0      # 总响应时间
    last_response_time: float = 0.0       # 上次响应时间
    last_check_time: Optional[datetime] = None  # 上次检查时间
    metadata: Dict[str, Any] = field(default_factory=dict)  # 元数据
    
    @property
    def url(self) -> str:
        """获取服务URL"""
        return f"http://{self.host}:{self.port}"
    
    @property
    def avg_response_time(self) -> float:
        """平均响应时间"""
        if self.total_requests == 0:
            return 0.0
        return self.total_response_time / self.total_requests
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.total_requests == 0:
            return 1.0
        return (self.total_requests - self.failed_requests) / self.total_requests
    
    def record_request_start(self):
        """记录请求开始"""
        self.connection_count += 1
        self.total_requests += 1
    
    def record_request_end(self, success: bool, response_time: float):
        """记录请求结束"""
        self.connection_count = max(0, self.connection_count - 1)
        self.last_response_time = response_time
        self.total_response_time += response_time
        if not success:
            self.failed_requests += 1
    
    def mark_healthy(self, healthy: bool):
        """标记健康状态"""
        self.healthy = healthy
        self.last_check_time = datetime.now()


class LoadBalancer:
    """
    负载均衡器
    
    支持多种负载均衡策略，自动选择健康的服务实例
    """
    
    def __init__(
        self,
        service_name: str,
        strategy: LoadBalanceStrategy = LoadBalanceStrategy.ROUND_ROBIN
    ):
        self.service_name = service_name
        self.strategy = strategy
        self.instances: List[ServiceInstance] = []
        self._rr_counter = 0  # 轮询计数器
        self._wrr_counter = 0  # 加权轮询计数器
        self._lock = asyncio.Lock()
    
    def add_instance(self, instance: ServiceInstance):
        """添加服务实例"""
        self.instances.append(instance)
    
    def remove_instance(self, instance_id: str) -> bool:
        """移除服务实例"""
        for i, inst in enumerate(self.instances):
            if inst.id == instance_id:
                self.instances.pop(i)
                return True
        return False
    
    def get_healthy_instances(self) -> List[ServiceInstance]:
        """获取健康的服务实例"""
        return [inst for inst in self.instances if inst.healthy]
    
    def select(self, client_id: Optional[str] = None) -> Optional[ServiceInstance]:
        """
        选择服务实例
        
        Args:
            client_id: 客户端标识(用于IP哈希策略)
            
        Returns:
            选中的服务实例，如果没有可用实例返回None
        """
        healthy_instances = self.get_healthy_instances()
        
        if not healthy_instances:
            return None
        
        if len(healthy_instances) == 1:
            return healthy_instances[0]
        
        # 根据策略选择
        if self.strategy == LoadBalanceStrategy.ROUND_ROBIN:
            return self._round_robin(healthy_instances)
        
        elif self.strategy == LoadBalanceStrategy.RANDOM:
            return self._random(healthy_instances)
        
        elif self.strategy == LoadBalanceStrategy.LEAST_CONNECTIONS:
            return self._least_connections(healthy_instances)
        
        elif self.strategy == LoadBalanceStrategy.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin(healthy_instances)
        
        elif self.strategy == LoadBalanceStrategy.IP_HASH:
            return self._ip_hash(healthy_instances, client_id)
        
        elif self.strategy == LoadBalanceStrategy.LEAST_RESPONSE_TIME:
            return self._least_response_time(healthy_instances)
        
        # 默认轮询
        return self._round_robin(healthy_instances)
    
    def _round_robin(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """轮询策略"""
        idx = self._rr_counter % len(instances)
        self._rr_counter += 1
        return instances[idx]
    
    def _random(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """随机策略"""
        return random.choice(instances)
    
    def _least_connections(
        self,
        instances: List[ServiceInstance]
    ) -> ServiceInstance:
        """最少连接策略"""
        return min(instances, key=lambda x: x.connection_count)
    
    def _weighted_round_robin(
        self,
        instances: List[ServiceInstance]
    ) -> ServiceInstance:
        """加权轮询策略"""
        total_weight = sum(inst.weight for inst in instances)
        
        # 计算当前位置
        pos = self._wrr_counter % total_weight
        self._wrr_counter += 1
        
        # 找到对应的实例
        current = 0
        for inst in instances:
            current += inst.weight
            if pos < current:
                return inst
        
        return instances[-1]
    
    def _ip_hash(
        self,
        instances: List[ServiceInstance],
        client_id: Optional[str]
    ) -> ServiceInstance:
        """IP哈希策略 - 保证同一客户端总是路由到同一实例"""
        if not client_id:
            # 没有客户端ID时使用随机
            return self._random(instances)
        
        # 计算哈希值
        hash_value = int(hashlib.md5(client_id.encode()).hexdigest(), 16)
        idx = hash_value % len(instances)
        return instances[idx]
    
    def _least_response_time(
        self,
        instances: List[ServiceInstance]
    ) -> ServiceInstance:
        """最小响应时间策略"""
        return min(instances, key=lambda x: x.avg_response_time)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取负载均衡统计"""
        healthy = self.get_healthy_instances()
        return {
            "service_name": self.service_name,
            "strategy": self.strategy.value,
            "total_instances": len(self.instances),
            "healthy_instances": len(healthy),
            "unhealthy_instances": len(self.instances) - len(healthy),
            "instances": [
                {
                    "id": inst.id,
                    "url": inst.url,
                    "healthy": inst.healthy,
                    "weight": inst.weight,
                    "connection_count": inst.connection_count,
                    "total_requests": inst.total_requests,
                    "failed_requests": inst.failed_requests,
                    "success_rate": round(inst.success_rate, 4),
                    "avg_response_time": round(inst.avg_response_time, 4),
                    "last_response_time": round(inst.last_response_time, 4)
                }
                for inst in self.instances
            ]
        }


class LoadBalancerRegistry:
    """负载均衡器注册表"""
    
    def __init__(self):
        self._balancers: Dict[str, LoadBalancer] = {}
        self._default_strategy = LoadBalanceStrategy.ROUND_ROBIN
    
    def get_or_create(
        self,
        service_name: str,
        strategy: Optional[LoadBalanceStrategy] = None
    ) -> LoadBalancer:
        """获取或创建负载均衡器"""
        if service_name not in self._balancers:
            self._balancers[service_name] = LoadBalancer(
                service_name=service_name,
                strategy=strategy or self._default_strategy
            )
        return self._balancers[service_name]
    
    def get(self, service_name: str) -> Optional[LoadBalancer]:
        """获取负载均衡器"""
        return self._balancers.get(service_name)
    
    def remove(self, service_name: str):
        """移除负载均衡器"""
        if service_name in self._balancers:
            del self._balancers[service_name]
    
    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有负载均衡器统计"""
        return {
            name: balancer.get_stats()
            for name, balancer in self._balancers.items()
        }


# 全局负载均衡器注册表
load_balancer_registry = LoadBalancerRegistry()


class ServicePool:
    """
    服务池 - 管理多个服务实例的生命周期
    """
    
    def __init__(
        self,
        service_name: str,
        strategy: LoadBalanceStrategy = LoadBalanceStrategy.ROUND_ROBIN,
        health_check_interval: int = 30
    ):
        self.service_name = service_name
        self.load_balancer = LoadBalancer(service_name, strategy)
        self.health_check_interval = health_check_interval
        self._health_check_task: Optional[asyncio.Task] = None
        self._running = False
    
    def add_instance(
        self,
        host: str,
        port: int,
        weight: int = 1,
        instance_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ServiceInstance:
        """添加服务实例"""
        instance = ServiceInstance(
            id=instance_id or f"{host}:{port}",
            host=host,
            port=port,
            weight=weight,
            metadata=metadata or {}
        )
        self.load_balancer.add_instance(instance)
        return instance
    
    async def select_instance(
        self,
        client_id: Optional[str] = None
    ) -> Optional[ServiceInstance]:
        """选择服务实例"""
        return self.load_balancer.select(client_id)
    
    async def start_health_check(self, health_check_func):
        """启动健康检查"""
        self._running = True
        self._health_check_task = asyncio.create_task(
            self._health_check_loop(health_check_func)
        )
    
    async def stop_health_check(self):
        """停止健康检查"""
        self._running = False
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
    
    async def _health_check_loop(self, health_check_func):
        """健康检查循环"""
        while self._running:
            try:
                for instance in self.load_balancer.instances:
                    try:
                        is_healthy = await health_check_func(instance)
                        instance.mark_healthy(is_healthy)
                    except Exception:
                        instance.mark_healthy(False)
                
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Health check error: {e}")
                await asyncio.sleep(self.health_check_interval)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取服务池统计"""
        return self.load_balancer.get_stats()
