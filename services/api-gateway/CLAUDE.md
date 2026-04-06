# API Gateway 项目配置

## 项目概述
Query Router API Gateway - 基于 FastAPI 的微服务网关，集成熔断器、重试、负载均衡、缓存等高级功能。

## 技术栈
- **框架**: FastAPI + Uvicorn
- **HTTP 客户端**: httpx (异步)
- **配置管理**: Pydantic Settings
- **核心模式**: Circuit Breaker, Retry, Load Balancer, Cache

## 目录结构
```
api-gateway/
├── app/
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理 (Pydantic Settings)
│   └── middleware/          # 中间件 (日志、限流)
├── core/                    # 核心功能模块
│   ├── circuit_breaker.py   # 熔断器 (CLOSED/OPEN/HALF_OPEN)
│   ├── retry.py             # 智能重试 (指数退避 + 抖动)
│   ├── load_balancer.py     # 负载均衡 (6种策略)
│   └── cache.py             # 缓存管理 (LRU)
├── services/                # 服务层
│   ├── registry.py          # 服务注册与发现
│   └── proxy.py             # 服务代理与请求转发
└── models/                  # 数据模型
    └── schemas.py           # Pydantic Schemas
```

## 构建命令
```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
# 或
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 语法检查
python -m py_compile app/main.py

# 健康检查
curl http://localhost:8000/health
```

## 代码规范
- **类型注解**: 所有函数必须添加类型注解
- **异步**: 优先使用 async/await，避免同步阻塞
- **错误处理**: 使用 try/except 捕获具体异常，记录日志
- **日志**: 使用结构化 JSON 日志，包含 request_id
- **配置**: 环境变量使用 GATEWAY_ 前缀

## 核心设计原则

### 1. 熔断器 (Circuit Breaker)
- 三态: CLOSED (正常) → OPEN (熔断) → HALF_OPEN (探测)
- 失败阈值: 5次
- 恢复超时: 30秒
- 半开测试: 3次成功恢复

### 2. 重试机制 (Retry)
- 策略: 指数退避 + 随机抖动
- 最大重试: 3次
- 基础延迟: 1秒
- 最大延迟: 60秒

### 3. 负载均衡 (Load Balancer)
- 策略: round_robin, random, least_connections, weighted_round_robin, ip_hash, least_response_time
- 默认: round_robin
- 健康检查: 30秒间隔

### 4. 缓存 (Cache)
- 类型: 本地内存缓存 (可扩展 Redis)
- 策略: LRU 淘汰
- 最大容量: 1000条目
- 默认 TTL: 300秒

## API 端点

### 健康检查
- `GET /health` - 网关和服务健康状态

### 服务管理
- `GET /services` - 列出所有服务
- `POST /services/register` - 注册新服务
- `DELETE /services/{id}` - 注销服务

### 监控指标
- `GET /metrics/circuit-breakers` - 熔断器状态
- `GET /metrics/load-balancers` - 负载均衡统计
- `GET /metrics/proxy` - 代理统计
- `GET /metrics/cache` - 缓存统计
- `GET /metrics/all` - 所有指标

### 控制接口
- `POST /circuit-breakers/{id}/reset` - 重置熔断器
- `POST /cache/clear` - 清空缓存

### 服务代理
- `/api/v1/intent/{path}` - 意图识别服务
- `/api/v1/sql-generator/{path}` - SQL生成服务
- `/api/v1/sql-query/{path}` - SQL查询服务
- `/{path}` - 前端服务

## 环境变量
```bash
# 基础配置
GATEWAY_PORT=8000
GATEWAY_LOG_LEVEL=INFO

# 服务URL
GATEWAY_INTENT_SERVICE_URL=http://localhost:8002
GATEWAY_SQL_GENERATOR_URL=http://localhost:8004
GATEWAY_SQL_QUERY_URL=http://localhost:8010

# 功能开关
GATEWAY_CIRCUIT_BREAKER_ENABLED=true
GATEWAY_RETRY_ENABLED=true
GATEWAY_RATE_LIMIT_ENABLED=true
GATEWAY_CACHE_ENABLED=true

# 限流配置
GATEWAY_RATE_LIMIT_REQUESTS=100
GATEWAY_RATE_LIMIT_WINDOW=60
```

## 已知问题
- 流式响应目前仅支持基础实现
- Redis 缓存后端待实现
- 分布式限流待实现

## 扩展计划
- [ ] Prometheus 指标导出
- [ ] OpenTelemetry 分布式追踪
- [ ] WebSocket 支持
- [ ] gRPC 代理支持
