"""
熔断器模块 - 防止级联故障
实现 Circuit Breaker 模式
"""

import time
import asyncio
from enum import Enum
from typing import Optional, Callable, Any
from dataclasses import dataclass
from functools import wraps


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = "closed"           # 关闭 - 正常服务
    OPEN = "open"               # 打开 - 熔断状态
    HALF_OPEN = "half_open"     # 半开 - 测试恢复


class CircuitBreakerOpenError(Exception):
    """熔断器打开异常"""
    pass


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""
    failure_threshold: int = 5          # 失败阈值
    recovery_timeout: float = 30.0      # 恢复超时时间(秒)
    half_open_max_calls: int = 3        # 半开状态最大测试调用次数
    success_threshold: int = 2          # 半开状态成功阈值


class CircuitBreaker:
    """
    熔断器实现
    
    状态流转:
    CLOSED -> (失败次数达到阈值) -> OPEN -> (超时) -> HALF_OPEN -> (成功次数达到阈值) -> CLOSED
                                                              -> (失败) -> OPEN
    """
    
    def __init__(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None
    ):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
        self.half_open_calls = 0
        
        self._lock = asyncio.Lock()
        
        # 统计信息
        self.total_calls = 0
        self.total_failures = 0
        self.total_successes = 0
        self.state_change_count = 0
    
    @property
    def is_closed(self) -> bool:
        return self.state == CircuitState.CLOSED
    
    @property
    def is_open(self) -> bool:
        return self.state == CircuitState.OPEN
    
    @property
    def is_half_open(self) -> bool:
        return self.state == CircuitState.HALF_OPEN
    
    def _should_attempt_reset(self) -> bool:
        """检查是否应该尝试重置(从 OPEN 到 HALF_OPEN)"""
        if self.last_failure_time is None:
            return True
        return (time.time() - self.last_failure_time) >= self.config.recovery_timeout
    
    async def _transition_to(self, new_state: CircuitState):
        """状态转换"""
        if self.state != new_state:
            old_state = self.state
            self.state = new_state
            self.state_change_count += 1
            
            # 重置计数器
            if new_state == CircuitState.CLOSED:
                self.failure_count = 0
                self.success_count = 0
                self.half_open_calls = 0
            elif new_state == CircuitState.OPEN:
                self.success_count = 0
                self.half_open_calls = 0
            elif new_state == CircuitState.HALF_OPEN:
                self.failure_count = 0
                self.success_count = 0
                self.half_open_calls = 0
    
    async def _on_success(self):
        """成功回调"""
        async with self._lock:
            self.total_successes += 1
            
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.config.success_threshold:
                    await self._transition_to(CircuitState.CLOSED)
            else:
                self.failure_count = 0
    
    async def _on_failure(self):
        """失败回调"""
        async with self._lock:
            self.total_failures += 1
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.state == CircuitState.HALF_OPEN:
                await self._transition_to(CircuitState.OPEN)
            elif self.failure_count >= self.config.failure_threshold:
                await self._transition_to(CircuitState.OPEN)
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        执行带熔断保护的函数
        
        Args:
            func: 要执行的异步函数
            *args, **kwargs: 函数参数
            
        Returns:
            函数执行结果
            
        Raises:
            CircuitBreakerOpenError: 熔断器打开时
        """
        async with self._lock:
            self.total_calls += 1
            
            # 检查熔断器状态
            if self.state == CircuitState.OPEN:
                if self._should_attempt_reset():
                    await self._transition_to(CircuitState.HALF_OPEN)
                else:
                    raise CircuitBreakerOpenError(
                        f"Circuit breaker '{self.name}' is OPEN. "
                        f"Service temporarily unavailable."
                    )
            
            elif self.state == CircuitState.HALF_OPEN:
                if self.half_open_calls >= self.config.half_open_max_calls:
                    raise CircuitBreakerOpenError(
                        f"Circuit breaker '{self.name}' is HALF_OPEN and "
                        f"max test calls reached."
                    )
                self.half_open_calls += 1
        
        # 执行函数
        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise
    
    def get_stats(self) -> dict:
        """获取熔断器统计信息"""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "half_open_calls": self.half_open_calls,
            "total_calls": self.total_calls,
            "total_failures": self.total_failures,
            "total_successes": self.total_successes,
            "state_change_count": self.state_change_count,
            "last_failure_time": self.last_failure_time,
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "half_open_max_calls": self.config.half_open_max_calls,
                "success_threshold": self.config.success_threshold
            }
        }
    
    async def reset(self):
        """手动重置熔断器"""
        async with self._lock:
            await self._transition_to(CircuitState.CLOSED)
            self.failure_count = 0
            self.success_count = 0
            self.half_open_calls = 0
            self.last_failure_time = None


class CircuitBreakerRegistry:
    """熔断器注册表 - 管理多个服务的熔断器"""
    
    def __init__(self):
        self._breakers: dict[str, CircuitBreaker] = {}
        self._default_config = CircuitBreakerConfig()
    
    def get_or_create(
        self,
        service_name: str,
        config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """获取或创建熔断器"""
        if service_name not in self._breakers:
            self._breakers[service_name] = CircuitBreaker(
                name=service_name,
                config=config or self._default_config
            )
        return self._breakers[service_name]
    
    def get(self, service_name: str) -> Optional[CircuitBreaker]:
        """获取熔断器"""
        return self._breakers.get(service_name)
    
    def remove(self, service_name: str):
        """移除熔断器"""
        if service_name in self._breakers:
            del self._breakers[service_name]
    
    def get_all_stats(self) -> dict:
        """获取所有熔断器统计"""
        return {
            name: breaker.get_stats()
            for name, breaker in self._breakers.items()
        }
    
    async def reset_all(self):
        """重置所有熔断器"""
        for breaker in self._breakers.values():
            await breaker.reset()


# 全局熔断器注册表
circuit_breaker_registry = CircuitBreakerRegistry()


def circuit_breaker(
    service_name: str,
    config: Optional[CircuitBreakerConfig] = None
):
    """
    熔断器装饰器
    
    使用示例:
        @circuit_breaker("my-service")
        async def call_my_service():
            return await http_client.get("http://my-service/api")
    """
    def decorator(func: Callable) -> Callable:
        breaker = circuit_breaker_registry.get_or_create(service_name, config)
        
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await breaker.call(func, *args, **kwargs)
        
        return wrapper
    return decorator
