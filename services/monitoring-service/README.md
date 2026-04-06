# 📊 监控服务 (Monitoring Service)

微服务监控和链路追踪服务，提供分布式追踪、性能指标和日志聚合功能。

## 🎯 功能特性

- **链路追踪**: 分布式请求追踪，可视化调用链
- **指标收集**: 性能指标统计（请求数、错误率、响应时间）
- **日志聚合**: 集中式日志收集和查询
- **监控仪表盘**: 可视化监控界面

## 🚀 快速开始

### 启动服务

```bash
cd services/monitoring-service
python main.py --port 8008
```

### 访问仪表盘

打开浏览器访问: http://localhost:8008/dashboard

## 📚 API 接口

### 链路追踪

#### 报告追踪跨度
```bash
curl -X POST http://localhost:8008/api/v1/spans \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "abc123",
    "span_id": "span001",
    "service": "api-gateway",
    "operation": "handle_request",
    "start_time": 1704067200.0,
    "end_time": 1704067200.1,
    "duration_ms": 100,
    "status": "ok"
  }'
```

#### 获取追踪列表
```bash
curl http://localhost:8008/api/v1/traces
```

#### 获取追踪详情
```bash
curl http://localhost:8008/api/v1/traces/abc123
```

#### 获取追踪时间线
```bash
curl http://localhost:8008/api/v1/traces/abc123/timeline
```

### 日志

#### 报告日志
```bash
curl -X POST http://localhost:8008/api/v1/logs \
  -H "Content-Type: application/json" \
  -d '{
    "timestamp": "2024-01-01T00:00:00Z",
    "level": "INFO",
    "service": "api-gateway",
    "message": "Request processed",
    "trace_id": "abc123"
  }'
```

#### 获取日志列表
```bash
# 所有日志
curl http://localhost:8008/api/v1/logs

# 按服务过滤
curl http://localhost:8008/api/v1/logs?service=api-gateway

# 按级别过滤
curl http://localhost:8008/api/v1/logs?level=ERROR
```

### 指标

#### 报告指标
```bash
curl -X POST http://localhost:8008/api/v1/metrics \
  -H "Content-Type: application/json" \
  -d '{
    "timestamp": 1704067200.0,
    "service": "api-gateway",
    "metric_type": "counter",
    "name": "requests",
    "value": 1,
    "labels": {"method": "GET", "path": "/api/v1/query"}
  }'
```

#### 获取统计信息
```bash
curl http://localhost:8008/api/v1/stats
```

## ⚙️ 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--host` | 0.0.0.0 | 服务监听地址 |
| `--port` | 8008 | 服务端口 |
| `--max-traces` | 1000 | 最大追踪数 |
| `--max-logs` | 10000 | 最大日志数 |

## 🏗️ 架构说明

### 数据流

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Service   │───▶│   Span/     │───▶│   Storage   │
│             │    │   Log/      │    │  (Memory)   │
│             │◀───│   Metric    │◀───│             │
└─────────────┘    └─────────────┘    └─────────────┘
                                              │
                                              ▼
                                       ┌─────────────┐
                                       │  Dashboard  │
                                       │   / API     │
                                       └─────────────┘
```

### 生产环境建议

当前使用内存存储，生产环境建议替换为：
- **追踪存储**: Elasticsearch / Jaeger
- **日志存储**: ELK Stack / Loki
- **指标存储**: Prometheus / InfluxDB

## 🔗 与其他服务集成

### API 网关集成示例

```python
# 在 API 网关中添加追踪代码
import httpx

async def trace_request(service: str, operation: str, request_id: str):
    start_time = time.time()
    
    # 执行实际请求
    response = await call_service(service, operation)
    
    end_time = time.time()
    
    # 报告追踪数据
    async with httpx.AsyncClient() as client:
        await client.post("http://localhost:8008/api/v1/spans", json={
            "trace_id": request_id,
            "span_id": generate_span_id(),
            "service": service,
            "operation": operation,
            "start_time": start_time,
            "end_time": end_time,
            "duration_ms": (end_time - start_time) * 1000,
            "status": "ok" if response.status_code < 400 else "error"
        })
```

## 📈 监控指标

服务自动收集以下指标：

- **request_count**: 请求总数
- **error_count**: 错误总数
- **duration**: 请求处理时间（毫秒）
- **error_rate**: 错误率
- **avg_duration_ms**: 平均响应时间

## 📝 日志格式

```json
{
  "timestamp": "2024-01-01T00:00:00Z",
  "level": "INFO",
  "service": "api-gateway",
  "message": "Request processed",
  "trace_id": "abc123",
  "span_id": "span001",
  "extra": {
    "duration_ms": 100,
    "status_code": 200
  }
}
```
