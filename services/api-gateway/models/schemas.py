"""
数据模型定义 - Pydantic Schemas
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


# ============== 基础模型 ==============

class GatewayResponse(BaseModel):
    """网关统一响应"""
    success: bool
    service: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    trace_id: Optional[str] = None
    duration_ms: Optional[float] = None


class ServiceInfo(BaseModel):
    """服务信息"""
    name: str
    url: str
    status: str
    endpoints: List[str]
    healthy: bool = True
    last_check: Optional[datetime] = None


# ============== 请求模型 ==============

class QueryRequest(BaseModel):
    """查询请求"""
    query: str = Field(..., description="用户自然语言查询")
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文信息")


class SQLExecuteRequest(BaseModel):
    """SQL执行请求"""
    sql: str = Field(..., description="要执行的SQL语句")
    database: Optional[str] = Field(default=None, description="目标数据库")


# ============== 路由配置模型 ==============

class RouteConfig(BaseModel):
    """路由配置模型"""
    service_id: str = Field(..., description="服务标识")
    name: str = Field(..., description="服务名称")
    url: str = Field(..., description="服务URL")
    prefix: str = Field(..., description="路由前缀")
    endpoints: List[str] = Field(default=[], description="端点列表")
    enabled: bool = Field(default=True, description="是否启用")
    methods: List[str] = Field(default=["GET", "POST"], description="允许的HTTP方法")
    description: str = Field(default="", description="服务描述")
    tags: List[str] = Field(default=[], description="API文档标签")
    health_check_path: str = Field(default="/health", description="健康检查路径")
    load_balance_strategy: str = Field(default="round_robin", description="负载均衡策略")
    circuit_breaker_enabled: bool = Field(default=True, description="是否启用熔断")
    retry_enabled: bool = Field(default=True, description="是否启用重试")


class RouteRegistrationRequest(BaseModel):
    """路由注册请求"""
    service_id: str = Field(..., description="服务标识")
    name: str = Field(..., description="服务名称")
    url: str = Field(..., description="服务URL")
    prefix: str = Field(..., description="路由前缀")
    endpoints: List[str] = Field(default=[], description="端点列表")
    enabled: bool = Field(default=True, description="是否启用")
    health_check_path: str = Field(default="/health", description="健康检查路径")


class RouteUpdateRequest(BaseModel):
    """路由更新请求"""
    name: Optional[str] = Field(None, description="服务名称")
    url: Optional[str] = Field(None, description="服务URL")
    prefix: Optional[str] = Field(None, description="路由前缀")
    endpoints: Optional[List[str]] = Field(None, description="端点列表")
    enabled: Optional[bool] = Field(None, description="是否启用")


# ============== 健康检查模型 ==============

class HealthStatus(BaseModel):
    """健康状态"""
    status: str = Field(..., description="状态: healthy/unhealthy")
    service: str = Field(..., description="服务名称")
    response_time_ms: Optional[float] = Field(None, description="响应时间")
    last_check: Optional[datetime] = Field(None, description="上次检查时间")
    error: Optional[str] = Field(None, description="错误信息")


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    gateway: str = Field(..., description="网关状态")
    services: Dict[str, HealthStatus] = Field(default_factory=dict, description="服务状态")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")


# ============== 熔断器模型 ==============

class CircuitBreakerStats(BaseModel):
    """熔断器统计"""
    name: str = Field(..., description="熔断器名称")
    state: str = Field(..., description="状态: closed/open/half_open")
    failure_count: int = Field(..., description="当前失败次数")
    success_count: int = Field(..., description="当前成功次数")
    total_calls: int = Field(..., description="总调用次数")
    total_failures: int = Field(..., description="总失败次数")
    total_successes: int = Field(..., description="总成功次数")
    state_change_count: int = Field(..., description="状态变更次数")


# ============== 负载均衡模型 ==============

class LoadBalancerStats(BaseModel):
    """负载均衡统计"""
    service_name: str = Field(..., description="服务名称")
    strategy: str = Field(..., description="负载均衡策略")
    total_instances: int = Field(..., description="总实例数")
    healthy_instances: int = Field(..., description="健康实例数")
    unhealthy_instances: int = Field(..., description="不健康实例数")


class ServiceInstanceInfo(BaseModel):
    """服务实例信息"""
    id: str = Field(..., description="实例ID")
    url: str = Field(..., description="服务URL")
    healthy: bool = Field(..., description="健康状态")
    weight: int = Field(..., description="权重")
    connection_count: int = Field(..., description="当前连接数")
    total_requests: int = Field(..., description="总请求数")
    failed_requests: int = Field(..., description="失败请求数")
    success_rate: float = Field(..., description="成功率")
    avg_response_time: float = Field(..., description="平均响应时间")


# ============== 缓存模型 ==============

class CacheStats(BaseModel):
    """缓存统计"""
    type: str = Field(..., description="缓存类型")
    size: int = Field(..., description="当前大小")
    max_size: Optional[int] = Field(None, description="最大大小")
    hit_count: Optional[int] = Field(None, description="命中次数")
    estimated_bytes: Optional[int] = Field(None, description="估计字节数")


# ============== 指标模型 ==============

class MetricValue(BaseModel):
    """指标值"""
    name: str = Field(..., description="指标名称")
    value: float = Field(..., description="指标值")
    labels: Dict[str, str] = Field(default_factory=dict, description="标签")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class GatewayMetrics(BaseModel):
    """网关指标"""
    request_count: int = Field(..., description="请求总数")
    request_duration_avg: float = Field(..., description="平均请求耗时")
    error_rate: float = Field(..., description="错误率")
    active_connections: int = Field(..., description="活跃连接数")
    service_health: Dict[str, bool] = Field(default_factory=dict, description="服务健康状态")
