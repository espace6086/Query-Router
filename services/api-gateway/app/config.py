"""
配置管理模块
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class GatewaySettings(BaseSettings):
    """网关配置"""
    
    # 基础配置
    app_name: str = "Query Router API Gateway"
    app_version: str = "2.0.0"
    debug: bool = False
    
    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    # 服务URL配置
    intent_service_url: str = "http://localhost:8002"
    sql_generator_url: str = "http://localhost:8004"
    sql_query_url: str = "http://localhost:8010"
    web_frontend_url: str = "http://localhost:8080"
    monitoring_service_url: str = "http://localhost:8008"
    
    # 负载均衡配置
    load_balance_strategy: str = "round_robin"  # round_robin/random/least_connections
    
    # 熔断器配置
    circuit_breaker_enabled: bool = True
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_recovery_timeout: float = 30.0
    circuit_breaker_half_open_max_calls: int = 3
    
    # 重试配置
    retry_enabled: bool = True
    retry_max_attempts: int = 3
    retry_base_delay: float = 1.0
    retry_max_delay: float = 60.0
    
    # 限流配置
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: int = 60
    
    # 缓存配置
    cache_enabled: bool = True
    cache_type: str = "local"  # local/redis
    cache_ttl: int = 300
    cache_max_size: int = 1000
    
    # 健康检查配置
    health_check_enabled: bool = True
    health_check_interval: int = 30
    health_check_timeout: float = 5.0
    
    # 监控配置
    metrics_enabled: bool = True
    metrics_port: int = 9090
    
    # CORS配置
    cors_origins: List[str] = ["*"]
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["*"]
    cors_allow_headers: List[str] = ["*"]
    
    # 日志配置
    log_level: str = "INFO"
    log_format: str = "json"  # json/text
    
    # 超时配置
    default_timeout: float = 60.0
    max_request_size: int = 10 * 1024 * 1024  # 10MB
    
    class Config:
        env_file = ".env"
        env_prefix = "GATEWAY_"
        case_sensitive = False


@lru_cache()
def get_settings() -> GatewaySettings:
    """获取配置(缓存)"""
    return GatewaySettings()


# 服务路由配置
DEFAULT_SERVICE_CONFIGS = [
    {
        "service_id": "intent",
        "name": "意图识别服务",
        "url": "http://localhost:8002",
        "prefix": "/api/v1/intent",
        "endpoints": ["/classify", "/health"],
        "enabled": True,
        "description": "自然语言意图识别",
        "tags": ["intent", "nlp"],
        "load_balance_strategy": "round_robin",
        "circuit_breaker_enabled": True,
        "retry_enabled": True
    },
    {
        "service_id": "sql-generator",
        "name": "SQL生成服务",
        "url": "http://localhost:8004",
        "prefix": "/api/v1/sql-generator",
        "endpoints": ["/generate", "/execute", "/health", "/database/info", "/database/tables"],
        "enabled": True,
        "description": "SQL生成和执行一体化服务",
        "tags": ["sql", "database"],
        "load_balance_strategy": "round_robin",
        "circuit_breaker_enabled": True,
        "retry_enabled": True
    },
    {
        "service_id": "sql-query",
        "name": "SQL查询服务",
        "url": "http://localhost:8010",
        "prefix": "/api/v1/sql-query",
        "endpoints": ["/query", "/health"],
        "enabled": True,
        "description": "SQL语义查询服务",
        "tags": ["sql", "query"],
        "load_balance_strategy": "round_robin",
        "circuit_breaker_enabled": True,
        "retry_enabled": True
    },
    {
        "service_id": "web-frontend",
        "name": "前端服务",
        "url": "http://localhost:8080",
        "prefix": "/",
        "endpoints": ["/", "/health"],
        "enabled": True,
        "description": "Web前端界面",
        "tags": ["frontend", "ui"],
        "load_balance_strategy": "round_robin",
        "circuit_breaker_enabled": False,
        "retry_enabled": False
    }
]


def get_service_configs() -> list:
    """获取服务配置列表"""
    settings = get_settings()
    
    # 从环境变量覆盖URL
    configs = []
    for config in DEFAULT_SERVICE_CONFIGS:
        config_copy = config.copy()
        
        # 根据服务ID覆盖URL
        if config["service_id"] == "intent":
            config_copy["url"] = settings.intent_service_url
        elif config["service_id"] == "sql-generator":
            config_copy["url"] = settings.sql_generator_url
        elif config["service_id"] == "sql-query":
            config_copy["url"] = settings.sql_query_url
        elif config["service_id"] == "web-frontend":
            config_copy["url"] = settings.web_frontend_url
        
        # 应用全局配置
        config_copy["load_balance_strategy"] = settings.load_balance_strategy
        config_copy["circuit_breaker_enabled"] = settings.circuit_breaker_enabled
        config_copy["retry_enabled"] = settings.retry_enabled
        
        configs.append(config_copy)
    
    return configs
