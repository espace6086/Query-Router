"""
API Gateway 主应用 - 重构版
集成熔断器、重试、负载均衡、缓存等高级功能
"""

import os
import sys
import time
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings, get_service_configs
from app.middleware.logging import LoggingMiddleware, setup_logging
from app.middleware.rate_limit import RateLimitMiddleware
from models.schemas import (
    GatewayResponse, RouteConfig, RouteRegistrationRequest,
    HealthCheckResponse, CircuitBreakerStats, LoadBalancerStats,
    CacheStats, QueryRequest
)
from services.registry import service_registry, RegisteredService
from services.proxy import service_proxy
from core.circuit_breaker import circuit_breaker_registry
from core.cache import cache_manager, CacheStrategy

# 设置日志
logger = setup_logging()


# ============== 生命周期管理 ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("API Gateway 启动中...", extra={"event": "startup"})
    
    # 注册默认服务
    configs = get_service_configs()
    for config_data in configs:
        config = RouteConfig(**config_data)
        service_registry.register(config)
        logger.info(f"Registered service: {config.service_id}")
    
    # 启动健康检查
    await service_registry.start_health_check()
    
    # 启动缓存清理
    if hasattr(cache_manager.backend, 'start'):
        await cache_manager.backend.start()
    
    # 执行初始健康检查
    health_results = await service_registry.health_check_all()
    for name, status in health_results.items():
        logger.info(f"Initial health check: {name}={status.status}")
    
    yield
    
    # 关闭时清理
    logger.info("API Gateway 关闭中...", extra={"event": "shutdown"})
    
    await service_registry.stop_health_check()
    await service_proxy.close()
    
    if hasattr(cache_manager.backend, 'stop'):
        await cache_manager.backend.stop()


# ============== 创建 FastAPI 应用 ==============

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="智能查询系统 API 网关 v2.0 - 集成熔断器、重试、负载均衡",
    version=settings.app_version,
    lifespan=lifespan
)

# 添加中间件
app.add_middleware(LoggingMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.rate_limit_requests,
    window=settings.rate_limit_window
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


# ============== 健康检查端点 ==============

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """网关健康检查"""
    services_health = await service_registry.health_check_all()
    
    # 检查网关自身状态
    gateway_status = "healthy"
    unhealthy_services = [
        name for name, status in services_health.items()
        if status.status != "healthy"
    ]
    
    if len(unhealthy_services) == len(services_health):
        gateway_status = "unhealthy"
    elif unhealthy_services:
        gateway_status = "degraded"
    
    return HealthCheckResponse(
        gateway=gateway_status,
        services=services_health
    )


# ============== 服务管理端点 ==============

@app.get("/services")
async def list_services():
    """列出所有服务"""
    services = service_registry.get_enabled_services()
    return {
        "services": [
            {
                "service_id": sid,
                "name": svc.config.name,
                "url": svc.config.url,
                "status": svc.health_status,
                "enabled": svc.config.enabled,
                "instances": len(svc.instances)
            }
            for sid, svc in services.items()
        ]
    }


@app.post("/services/register")
async def register_service(request: RouteRegistrationRequest):
    """注册新服务"""
    config = RouteConfig(
        service_id=request.service_id,
        name=request.name,
        url=request.url,
        prefix=request.prefix,
        endpoints=request.endpoints,
        enabled=request.enabled,
        health_check_path=request.health_check_path
    )
    
    service = service_registry.register(config)
    
    return {
        "success": True,
        "message": f"Service '{request.service_id}' registered successfully",
        "service": {
            "service_id": request.service_id,
            "name": request.name,
            "url": request.url,
            "instances": len(service.instances)
        }
    }


@app.delete("/services/{service_id}")
async def unregister_service(service_id: str):
    """注销服务"""
    success = service_registry.unregister(service_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Service '{service_id}' not found")
    
    return {
        "success": True,
        "message": f"Service '{service_id}' unregistered"
    }


# ============== 监控端点 ==============

@app.get("/metrics/circuit-breakers")
async def get_circuit_breaker_metrics():
    """获取熔断器指标"""
    stats = circuit_breaker_registry.get_all_stats()
    return {
        "circuit_breakers": stats
    }


@app.get("/metrics/load-balancers")
async def get_load_balancer_metrics():
    """获取负载均衡指标"""
    from core.load_balancer import load_balancer_registry
    stats = load_balancer_registry.get_all_stats()
    return {
        "load_balancers": stats
    }


@app.get("/metrics/proxy")
async def get_proxy_metrics():
    """获取代理指标"""
    return service_proxy.get_stats()


@app.get("/metrics/cache")
async def get_cache_metrics():
    """获取缓存指标"""
    return cache_manager.get_stats()


@app.get("/metrics/all")
async def get_all_metrics():
    """获取所有指标"""
    from core.load_balancer import load_balancer_registry
    
    return {
        "circuit_breakers": circuit_breaker_registry.get_all_stats(),
        "load_balancers": load_balancer_registry.get_all_stats(),
        "proxy": service_proxy.get_stats(),
        "cache": cache_manager.get_stats(),
        "services": service_registry.get_all_stats()
    }


# ============== 控制端点 ==============

@app.post("/circuit-breakers/{service_id}/reset")
async def reset_circuit_breaker(service_id: str):
    """重置熔断器"""
    breaker = circuit_breaker_registry.get(service_id)
    if not breaker:
        raise HTTPException(
            status_code=404,
            detail=f"Circuit breaker for '{service_id}' not found"
        )
    
    await breaker.reset()
    return {
        "success": True,
        "message": f"Circuit breaker for '{service_id}' reset"
    }


@app.post("/cache/clear")
async def clear_cache():
    """清空缓存"""
    await cache_manager.clear()
    return {
        "success": True,
        "message": "Cache cleared"
    }


# ============== 代理端点 ==============

async def proxy_to_service(
    request: Request,
    service_id: str,
    path: str = ""
):
    """代理请求到服务"""
    return await service_proxy.proxy_request(
        service_id=service_id,
        request=request,
        path=path
    )


# ============== 统一查询端点 ==============

@app.post("/api/v1/query")
async def unified_query(request: QueryRequest):
    """
    统一查询接口 - API Gateway 统一管理和转发
    
    流程：
    1. Web前端 → API Gateway (8000)
    2. API Gateway → Intent服务 (8002) 进行语义解析
    3. API Gateway → SQL-Query服务 (8010) 生成SQL
    4. API Gateway → SQL-Service (8004) 执行SQL
    
    Args:
        request: QueryRequest - 用户查询请求
        
    Returns:
        统一的查询结果，包含意图识别、SQL生成、执行结果
    """
    import httpx
    from app.config import get_settings
    
    query = request.query
    logger.info(f"统一查询请求: {query}", extra={"event": "query_start"})
    
    # 获取服务配置
    settings = get_settings()
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            # 步骤1: 意图识别 (Intent Service - 8002)
            logger.info("开始意图识别...", extra={"event": "intent_start"})
            
            intent_response = await client.post(
                f"{settings.intent_service_url}/classify",
                json={"query": query}
            )
            intent_response.raise_for_status()
            intent_data = intent_response.json()
            
            logger.info(f"意图识别结果: {intent_data.get('intent')}", extra={"event": "intent_complete"})
            
            # 获取意图名称
            intent_name = intent_data.get('result', {}).get('intent', intent_data.get('intent'))
            
            # 如果不是查询意图，直接返回
            if intent_name not in ['QUERY', 'query', 'manpower_analysis', 'staff_info', 'unknown']:
                return {
                    "success": True,
                    "query": query,
                    "intent": intent_data,
                    "message": intent_data.get('explanation', '该查询不是数据查询意图')
                }
            
            # 步骤2: SQL生成 (SQL-Query Service - 8010)
            logger.info("开始SQL生成...", extra={"event": "sql_gen_start"})
            
            sql_response = await client.post(
                f"{settings.sql_query_url}/generate-sql",
                json={"query": query}
            )
            sql_response.raise_for_status()
            sql_data = sql_response.json()
            
            logger.info(f"SQL生成结果: {sql_data.get('success')}", extra={"event": "sql_gen_complete"})
            
            # 如果SQL生成失败，返回错误
            if not sql_data.get('success'):
                return {
                    "success": False,
                    "query": query,
                    "intent": intent_data,
                    "sql_semantics": sql_data.get('semantic_structure'),
                    "error": sql_data.get('error', 'SQL生成失败')
                }
            
            # 步骤3: SQL执行 (SQL-Service - 8004)
            logger.info("开始SQL执行...", extra={"event": "sql_exec_start"})
            
            exec_response = await client.post(
                f"{settings.sql_generator_url}/execute",
                json={
                    "sql": sql_data.get('sql'),
                    "params": sql_data.get('params', [])
                }
            )
            exec_response.raise_for_status()
            exec_data = exec_response.json()
            
            logger.info(f"SQL执行完成", extra={"event": "sql_exec_complete"})
            
            # 检查SQL执行是否成功
            if not exec_data.get('success', False):
                return {
                    "success": False,
                    "query": query,
                    "intent": intent_data,
                    "sql_semantics": sql_data.get('semantic_structure'),
                    "sql": sql_data.get('sql'),
                    "sql_explanation": sql_data.get('explanation'),
                    "error": exec_data.get('error_message', 'SQL执行失败'),
                    "error_detail": exec_data.get('error_detail'),
                    "execution_time": exec_data.get('execution_time')
                }
            
            # 返回完整结果
            return {
                "success": True,
                "query": query,
                "intent": intent_data,
                "sql_semantics": sql_data.get('semantic_structure'),
                "sql": sql_data.get('sql'),
                "sql_explanation": sql_data.get('explanation'),
                "data": exec_data.get('data'),
                "columns": exec_data.get('columns'),
                "row_count": exec_data.get('row_count', 0),
                "total_rows": exec_data.get('total_rows', 0),
                "execution_time": exec_data.get('execution_time')
            }
            
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP错误: {e.response.status_code}", extra={"event": "http_error"})
        return {
            "success": False,
            "query": query,
            "error": f"HTTP错误: {e.response.status_code}"
        }
    except Exception as e:
        logger.error(f"统一查询失败: {str(e)}", extra={"event": "query_error"})
        return {
            "success": False,
            "query": query,
            "error": str(e)
        }


# 意图识别服务路由
@app.api_route("/api/v1/intent/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def intent_service_proxy(request: Request, path: str = ""):
    """意图识别服务代理"""
    return await proxy_to_service(request, "intent", f"/{path}")


# SQL生成服务路由
@app.api_route("/api/v1/sql-generator/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def sql_generator_proxy(request: Request, path: str = ""):
    """SQL生成服务代理"""
    return await proxy_to_service(request, "sql-generator", f"/{path}")


# SQL查询服务路由
@app.api_route("/api/v1/sql-query/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def sql_query_proxy(request: Request, path: str = ""):
    """SQL查询服务代理"""
    return await proxy_to_service(request, "sql-query", f"/{path}")


# 前端服务路由
@app.api_route("/{path:path}", methods=["GET", "POST"])
async def frontend_proxy(request: Request, path: str = ""):
    """前端服务代理"""
    # 跳过API路径
    if request.url.path.startswith("/api/"):
        raise HTTPException(status_code=404, detail="Not found")
    return await proxy_to_service(request, "web-frontend", f"/{path}")


# ============== 主入口 ==============

if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        workers=settings.workers
    )