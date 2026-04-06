"""
缓存管理模块 - 支持本地缓存和 Redis 缓存
"""

import time
import hashlib
import pickle
import json
import asyncio
from typing import Any, Optional, Callable, Dict, List
from dataclasses import dataclass
from functools import wraps
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    created_at: float
    expires_at: Optional[float]
    access_count: int = 0
    last_accessed: float = 0


class CacheBackend:
    """缓存后端接口"""
    
    async def get(self, key: str) -> Optional[Any]:
        raise NotImplementedError
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        raise NotImplementedError
    
    async def delete(self, key: str) -> bool:
        raise NotImplementedError
    
    async def exists(self, key: str) -> bool:
        raise NotImplementedError
    
    async def clear(self) -> bool:
        raise NotImplementedError
    
    async def keys(self, pattern: str = "*") -> List[str]:
        raise NotImplementedError


class LocalCacheBackend(CacheBackend):
    """本地内存缓存后端"""
    
    def __init__(self, max_size: int = 1000, cleanup_interval: int = 60):
        self._cache: Dict[str, CacheEntry] = {}
        self._max_size = max_size
        self._cleanup_interval = cleanup_interval
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self):
        """启动清理任务"""
        self._running = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def stop(self):
        """停止清理任务"""
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
    
    async def _cleanup_loop(self):
        """定期清理过期条目"""
        while self._running:
            try:
                await self._cleanup_expired()
                await asyncio.sleep(self._cleanup_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cache cleanup error: {e}")
                await asyncio.sleep(self._cleanup_interval)
    
    async def _cleanup_expired(self):
        """清理过期条目"""
        async with self._lock:
            now = time.time()
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.expires_at and entry.expires_at < now
            ]
            for key in expired_keys:
                del self._cache[key]
            
            # LRU 淘汰
            if len(self._cache) > self._max_size:
                # 按最后访问时间排序，淘汰最老的
                sorted_items = sorted(
                    self._cache.items(),
                    key=lambda x: x[1].last_accessed
                )
                to_remove = len(self._cache) - self._max_size
                for key, _ in sorted_items[:to_remove]:
                    del self._cache[key]
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            
            # 检查是否过期
            if entry.expires_at and entry.expires_at < time.time():
                del self._cache[key]
                return None
            
            # 更新访问统计
            entry.access_count += 1
            entry.last_accessed = time.time()
            
            return entry.value
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """设置缓存值"""
        async with self._lock:
            now = time.time()
            expires_at = now + ttl if ttl else None
            
            self._cache[key] = CacheEntry(
                key=key,
                value=value,
                created_at=now,
                expires_at=expires_at,
                last_accessed=now
            )
            return True
    
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return False
            if entry.expires_at and entry.expires_at < time.time():
                del self._cache[key]
                return False
            return True
    
    async def clear(self) -> bool:
        """清空缓存"""
        async with self._lock:
            self._cache.clear()
            return True
    
    async def keys(self, pattern: str = "*") -> List[str]:
        """获取所有键"""
        async with self._lock:
            # 简单实现：不支持通配符
            if pattern == "*":
                return list(self._cache.keys())
            return [k for k in self._cache.keys() if pattern in k]
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        total_size = sum(
            len(pickle.dumps(entry.value))
            for entry in self._cache.values()
        )
        return {
            "type": "local",
            "size": len(self._cache),
            "max_size": self._max_size,
            "estimated_bytes": total_size,
            "hit_count": sum(e.access_count for e in self._cache.values())
        }


class CacheManager:
    """
    缓存管理器
    
    支持多种缓存策略和序列化方式
    """
    
    def __init__(
        self,
        backend: Optional[CacheBackend] = None,
        default_ttl: int = 300,
        key_prefix: str = ""
    ):
        self.backend = backend or LocalCacheBackend()
        self.default_ttl = default_ttl
        self.key_prefix = key_prefix
    
    def _generate_key(
        self,
        prefix: str,
        *args,
        **kwargs
    ) -> str:
        """生成缓存键"""
        key_data = f"{prefix}:{str(args)}:{str(kwargs)}"
        hash_key = hashlib.md5(key_data.encode()).hexdigest()
        return f"{self.key_prefix}{prefix}:{hash_key}"
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        return await self.backend.get(key)
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """设置缓存值"""
        ttl = ttl or self.default_ttl
        return await self.backend.set(key, value, ttl)
    
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        return await self.backend.delete(key)
    
    async def get_or_set(
        self,
        key: str,
        default_func: Callable,
        ttl: Optional[int] = None
    ) -> Any:
        """获取或设置缓存值"""
        value = await self.get(key)
        if value is not None:
            return value
        
        # 执行默认函数获取值
        if asyncio.iscoroutinefunction(default_func):
            value = await default_func()
        else:
            value = default_func()
        
        await self.set(key, value, ttl)
        return value
    
    def cached(
        self,
        prefix: str,
        ttl: Optional[int] = None,
        key_func: Optional[Callable] = None
    ):
        """
        缓存装饰器
        
        使用示例:
            @cache_manager.cached("user", ttl=600)
            async def get_user(user_id: int):
                return await db.get_user(user_id)
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # 生成缓存键
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = self._generate_key(prefix, *args, **kwargs)
                
                # 尝试从缓存获取
                cached_value = await self.get(cache_key)
                if cached_value is not None:
                    logger.debug(f"Cache hit: {cache_key}")
                    return cached_value
                
                # 执行函数
                result = await func(*args, **kwargs)
                
                # 存入缓存
                await self.set(cache_key, result, ttl)
                logger.debug(f"Cache set: {cache_key}")
                
                return result
            
            return wrapper
        return decorator
    
    async def invalidate(self, pattern: str):
        """使缓存失效"""
        keys = await self.backend.keys(pattern)
        for key in keys:
            await self.backend.delete(key)
    
    async def clear(self):
        """清空缓存"""
        await self.backend.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        if hasattr(self.backend, 'get_stats'):
            return self.backend.get_stats()
        return {"type": "unknown"}


# 全局缓存管理器
cache_manager = CacheManager()


# 便捷函数
async def cached(
    prefix: str,
    ttl: Optional[int] = None
):
    """便捷缓存装饰器"""
    return cache_manager.cached(prefix, ttl)


class CacheStrategy:
    """缓存策略"""
    
    @staticmethod
    def short_term() -> int:
        """短期缓存 - 1分钟"""
        return 60
    
    @staticmethod
    def medium_term() -> int:
        """中期缓存 - 5分钟"""
        return 300
    
    @staticmethod
    def long_term() -> int:
        """长期缓存 - 1小时"""
        return 3600
    
    @staticmethod
    def permanent() -> int:
        """永久缓存 - 1天"""
        return 86400
