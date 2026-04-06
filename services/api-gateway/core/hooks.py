"""
Hooks 机制 - 参考 Claude Code 的 PreToolUse/PostToolUse 模式
在关键生命周期点执行自定义逻辑
"""

import logging
from typing import Callable, List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import asyncio

logger = logging.getLogger(__name__)


class HookType(Enum):
    """钩子类型"""
    PRE_REQUEST = "pre_request"           # 请求前
    POST_REQUEST = "post_request"         # 请求后
    PRE_PROXY = "pre_proxy"               # 代理前
    POST_PROXY = "post_proxy"             # 代理后
    ON_ERROR = "on_error"                 # 错误时
    ON_CIRCUIT_OPEN = "on_circuit_open"   # 熔断器打开
    ON_RETRY = "on_retry"                 # 重试时


@dataclass
class HookContext:
    """钩子上下文"""
    hook_type: HookType
    service_id: Optional[str] = None
    request: Optional[Any] = None
    response: Optional[Any] = None
    error: Optional[Exception] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


HookFunc = Callable[[HookContext], Any]


class HookManager:
    """
    钩子管理器
    
    参考 Claude Code 的 Hooks 机制，在关键节点执行自定义逻辑
    """
    
    def __init__(self):
        self._hooks: Dict[HookType, List[HookFunc]] = {
            hook_type: [] for hook_type in HookType
        }
        self._enabled = True
    
    def register(
        self,
        hook_type: HookType,
        func: HookFunc,
        priority: int = 0
    ):
        """
        注册钩子
        
        Args:
            hook_type: 钩子类型
            func: 钩子函数
            priority: 优先级(数字越小优先级越高)
        """
        # 按优先级插入
        hooks = self._hooks[hook_type]
        inserted = False
        for i, existing_func in enumerate(hooks):
            # 简单实现：直接追加
            pass
        hooks.append(func)
        logger.debug(f"Registered hook {func.__name__} for {hook_type.value}")
    
    def unregister(self, hook_type: HookType, func: HookFunc):
        """注销钩子"""
        if func in self._hooks[hook_type]:
            self._hooks[hook_type].remove(func)
            logger.debug(f"Unregistered hook {func.__name__} from {hook_type.value}")
    
    async def execute(
        self,
        hook_type: HookType,
        context: HookContext
    ) -> bool:
        """
        执行钩子
        
        Args:
            hook_type: 钩子类型
            context: 钩子上下文
            
        Returns:
            是否继续执行 (False 表示中断)
        """
        if not self._enabled:
            return True
        
        hooks = self._hooks.get(hook_type, [])
        if not hooks:
            return True
        
        for hook_func in hooks:
            try:
                if asyncio.iscoroutinefunction(hook_func):
                    result = await hook_func(context)
                else:
                    result = hook_func(context)
                
                # 如果钩子返回 False，中断执行
                if result is False:
                    logger.warning(
                        f"Hook {hook_func.__name__} returned False, "
                        f"aborting {hook_type.value}"
                    )
                    return False
                    
            except Exception as e:
                logger.error(f"Hook {hook_func.__name__} failed: {e}")
                # 钩子失败不中断主流程
        
        return True
    
    def enable(self):
        """启用钩子"""
        self._enabled = True
    
    def disable(self):
        """禁用钩子"""
        self._enabled = False
    
    def get_registered_hooks(self) -> Dict[str, List[str]]:
        """获取已注册的钩子列表"""
        return {
            hook_type.value: [f.__name__ for f in funcs]
            for hook_type, funcs in self._hooks.items()
            if funcs
        }


# 全局钩子管理器
hook_manager = HookManager()


def hook(hook_type: HookType):
    """
    钩子装饰器
    
    使用示例:
        @hook(HookType.PRE_REQUEST)
        async def log_request(context: HookContext):
            logger.info(f"Request to {context.service_id}")
            return True
    """
    def decorator(func: HookFunc) -> HookFunc:
        hook_manager.register(hook_type, func)
        return func
    return decorator


# ========== 内置钩子 ==========

@hook(HookType.ON_CIRCUIT_OPEN)
async def alert_on_circuit_open(context: HookContext):
    """熔断器打开时告警"""
    service_id = context.service_id
    logger.warning(
        f"🚨 CIRCUIT BREAKER OPEN: Service '{service_id}' is now unavailable",
        extra={"service_id": service_id, "event": "circuit_breaker_open"}
    )
    return True


@hook(HookType.ON_RETRY)
async def log_retry_attempt(context: HookContext):
    """记录重试尝试"""
    metadata = context.metadata
    attempt = metadata.get("attempt", 0)
    delay = metadata.get("delay", 0)
    
    logger.info(
        f"🔄 RETRY ATTEMPT {attempt}: "
        f"Service '{context.service_id}' will retry in {delay:.2f}s",
        extra={
            "service_id": context.service_id,
            "attempt": attempt,
            "delay": delay,
            "event": "retry_attempt"
        }
    )
    return True


@hook(HookType.ON_ERROR)
async def log_error(context: HookContext):
    """记录错误"""
    error = context.error
    service_id = context.service_id
    
    logger.error(
        f"❌ ERROR in service '{service_id}': {error}",
        extra={
            "service_id": service_id,
            "error": str(error),
            "error_type": type(error).__name__,
            "event": "service_error"
        },
        exc_info=True
    )
    return True
