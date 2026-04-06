"""
智能重试模块 - 指数退避 + 抖动
"""

import asyncio
import random
import time
import logging
from typing import Callable, TypeVar, Optional, Tuple, Any
from dataclasses import dataclass
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class RetryConfig:
    """重试配置"""
    max_attempts: int = 3                    # 最大重试次数
    base_delay: float = 1.0                  # 基础延迟(秒)
    max_delay: float = 60.0                  # 最大延迟(秒)
    exponential_base: float = 2.0            # 指数基数
    jitter: bool = True                      # 是否启用抖动
    jitter_factor: float = 0.1               # 抖动因子
    retryable_exceptions: Tuple[type, ...] = (Exception,)  # 可重试的异常
    on_retry: Optional[Callable[[int, float, Exception], Any]] = None


class RetryExhaustedError(Exception):
    """重试耗尽异常"""
    
    def __init__(self, message: str, last_exception: Exception, attempts: int):
        super().__init__(message)
        self.last_exception = last_exception
        self.attempts = attempts


class RetryPolicy:
    """
    重试策略实现
    
    支持:
    - 指数退避
    - 随机抖动
    - 自定义重试条件
    - 重试回调
    """
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
    
    def calculate_delay(self, attempt: int) -> float:
        """
        计算延迟时间
        
        公式: min(base_delay * exponential_base^(attempt-1), max_delay) + jitter
        """
        # 指数退避
        delay = min(
            self.config.base_delay * (self.config.exponential_base ** (attempt - 1)),
            self.config.max_delay
        )
        
        # 添加抖动 (避免惊群效应)
        if self.config.jitter:
            jitter_amount = delay * self.config.jitter_factor
            jitter = random.uniform(-jitter_amount, jitter_amount)
            delay = max(0, delay + jitter)
        
        return delay
    
    async def execute(
        self,
        func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        执行带重试的函数
        
        Args:
            func: 要执行的异步函数
            *args, **kwargs: 函数参数
            
        Returns:
            函数执行结果
            
        Raises:
            RetryExhaustedError: 重试次数耗尽
        """
        last_exception: Optional[Exception] = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                result = await func(*args, **kwargs)
                
                if attempt > 1:
                    logger.info(
                        f"Function succeeded after {attempt} attempts"
                    )
                
                return result
                
            except self.config.retryable_exceptions as e:
                last_exception = e
                
                if attempt == self.config.max_attempts:
                    logger.warning(
                        f"All {self.config.max_attempts} retry attempts exhausted"
                    )
                    break
                
                # 计算等待时间
                delay = self.calculate_delay(attempt)
                
                logger.warning(
                    f"Attempt {attempt}/{self.config.max_attempts} failed: {e}. "
                    f"Retrying in {delay:.2f}s..."
                )
                
                # 回调通知
                if self.config.on_retry:
                    try:
                        await self.config.on_retry(attempt, delay, e)
                    except Exception as callback_error:
                        logger.error(f"Retry callback error: {callback_error}")
                
                await asyncio.sleep(delay)
        
        # 重试耗尽
        raise RetryExhaustedError(
            f"Function failed after {self.config.max_attempts} attempts. "
            f"Last error: {last_exception}",
            last_exception=last_exception,
            attempts=self.config.max_attempts
        )


class RetryRegistry:
    """重试策略注册表"""
    
    def __init__(self):
        self._policies: dict[str, RetryPolicy] = {}
        self._default_config = RetryConfig()
    
    def register(
        self,
        name: str,
        config: Optional[RetryConfig] = None
    ) -> RetryPolicy:
        """注册重试策略"""
        policy = RetryPolicy(config or self._default_config)
        self._policies[name] = policy
        return policy
    
    def get(self, name: str) -> Optional[RetryPolicy]:
        """获取重试策略"""
        return self._policies.get(name)
    
    def get_or_default(self, name: str) -> RetryPolicy:
        """获取重试策略，不存在则返回默认"""
        return self._policies.get(name) or RetryPolicy(self._default_config)


# 全局重试注册表
retry_registry = RetryRegistry()


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retryable_exceptions: Tuple[type, ...] = (Exception,),
    jitter: bool = True
):
    """
    重试装饰器
    
    使用示例:
        @retry(max_attempts=3, base_delay=1.0)
        async def call_api():
            return await http_client.get("http://api.example.com")
    """
    config = RetryConfig(
        max_attempts=max_attempts,
        base_delay=base_delay,
        max_delay=max_delay,
        retryable_exceptions=retryable_exceptions,
        jitter=jitter
    )
    policy = RetryPolicy(config)
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await policy.execute(func, *args, **kwargs)
        
        return wrapper
    return decorator


# 预定义的重试策略
class RetryPresets:
    """预定义重试策略"""
    
    @staticmethod
    def gentle() -> RetryConfig:
        """温和策略 - 适合非关键操作"""
        return RetryConfig(
            max_attempts=2,
            base_delay=0.5,
            max_delay=5.0
        )
    
    @staticmethod
    def normal() -> RetryConfig:
        """标准策略 - 默认配置"""
        return RetryConfig()
    
    @staticmethod
    def aggressive() -> RetryConfig:
        """激进策略 - 适合关键操作"""
        return RetryConfig(
            max_attempts=5,
            base_delay=1.0,
            max_delay=60.0,
            exponential_base=2.0
        )
    
    @staticmethod
    def http_safe() -> RetryConfig:
        """HTTP 安全策略 - 只重试安全的方法"""
        import httpx
        return RetryConfig(
            max_attempts=3,
            base_delay=1.0,
            max_delay=30.0,
            retryable_exceptions=(
                httpx.ConnectError,
                httpx.TimeoutException,
                httpx.NetworkError,
                httpx.HTTPStatusError  # 5xx 错误
            )
        )


# 便捷函数
async def with_retry(
    func: Callable[..., T],
    *args,
    max_attempts: int = 3,
    base_delay: float = 1.0,
    **kwargs
) -> T:
    """便捷重试函数"""
    policy = RetryPolicy(RetryConfig(
        max_attempts=max_attempts,
        base_delay=base_delay
    ))
    return await policy.execute(func, *args, **kwargs)
