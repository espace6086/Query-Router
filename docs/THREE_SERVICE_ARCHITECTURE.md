# 🏗️ 三微服务架构总览

## 📋 架构概述

Query-Router系统现已升级为完整的三微服务架构，包含意图识别、SQL生成和SQL执行三个核心服务，实现了从自然语言查询到数据库执行的完整流程。

### 🎯 服务分工

```mermaid
graph LR
    A[用户查询] --> B[意图识别服务]
    B --> C[SQL生成服务]
    C --> D[SQL执行服务]
    D --> E[PostgreSQL数据库]
    E --> F[执行结果]
    F --> D
    D --> C
    C --> B
    B --> G[最终响应]
```

## 🎯 三大核心服务

### 1. 🎯 意图识别服务 (Intent Service)
- **端口**: 8002
- **职责**: 智能识别用户查询意图
- **技术**: Ollama + qwen3:8b + 动态配置
- **输出**: 意图类型和置信度

### 2. 🗄️ SQL生成服务 (SQL Generation Service)
- **端口**: 8004
- **职责**: 根据意图生成SQL语句
- **技术**: Ollama + qwen3:8b + PostgreSQL规范
- **输出**: 标准SQL语句

### 3. ⚡ SQL执行服务 (SQL Execution Service)
- **端口**: 8006
- **职责**: 执行SQL并返回结果
- **技术**: PostgreSQL + 连接池 + 安全验证
- **输出**: 结构化执行结果

## 🏛️ 完整架构图

```mermaid
graph TB
    subgraph "客户端层"
        A[Web应用]
        B[移动应用]
        C[API客户端]
    end
    
    subgraph "API网关层"
        D[负载均衡器]
        E[API网关]
    end
    
    subgraph "微服务层"
        F[意图识别服务<br/>端口8002]
        G[SQL生成服务<br/>端口8004]
        H[SQL执行服务<br/>端口8006]
    end
    
    subgraph "AI层"
        I[Ollama服务<br/>端口11434]
        J[qwen3:8b模型]
    end
    
    subgraph "数据层"
        K[PostgreSQL数据库<br/>端口5432]
        L[连接池]
    end
    
    subgraph "配置层"
        M[意图配置]
        N[SQL配置]
        O[数据库配置]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    E --> G
    E --> H
    F --> I
    G --> I
    I --> J
    H --> K
    K --> L
    F --> M
    G --> N
    H --> O
```

## 🔄 数据流架构

### 完整查询流程

```mermaid
sequenceDiagram
    participant C as 客户端
    participant I as 意图识别服务
    participant S as SQL生成服务
    participant E as SQL执行服务
    participant D as PostgreSQL数据库
    participant O as Ollama服务
    
    C->>I: POST /classify {query}
    I->>O: 发送查询到LLM
    O->>I: 返回意图类型
    I->>C: 返回意图结果
    
    C->>S: POST /generate {intent, query}
    S->>O: 发送意图和查询
    O->>S: 返回SQL语句
    S->>C: 返回SQL语句
    
    C->>E: POST /execute {sql}
    E->>D: 执行SQL语句
    D->>E: 返回查询结果
    E->>C: 返回执行结果
```

### 服务间通信

| 源服务 | 目标服务 | 通信方式 | 数据格式 |
|--------|----------|----------|----------|
| 客户端 | 意图识别 | HTTP POST | JSON |
| 客户端 | SQL生成 | HTTP POST | JSON |
| 客户端 | SQL执行 | HTTP POST | JSON |
| 意图识别 | Ollama | HTTP | JSON |
| SQL生成 | Ollama | HTTP | JSON |
| SQL执行 | PostgreSQL | TCP | SQL |

## 📊 服务对比

### 功能对比

| 特性 | 意图识别 | SQL生成 | SQL执行 |
|------|----------|---------|----------|
| **主要功能** | 意图分类 | SQL生成 | SQL执行 |
| **输入** | 自然语言 | 意图+查询 | SQL语句 |
| **输出** | 意图类型 | SQL语句 | 执行结果 |
| **AI依赖** | ✅ 需要 | ✅ 需要 | ❌ 不需要 |
| **数据库依赖** | ❌ 不需要 | ❌ 不需要 | ✅ 需要 |
| **端口** | 8002 | 8004 | 8006 |

### 技术栈对比

| 组件 | 意图识别 | SQL生成 | SQL执行 |
|------|----------|---------|----------|
| **Web框架** | Python HTTP | Python HTTP | Python HTTP |
| **AI模型** | qwen3:8b | qwen3:8b | 无 |
| **数据库** | 无 | 无 | PostgreSQL |
| **连接池** | 无 | 无 | ✅ 有 |
| **配置管理** | ✅ 动态配置 | ✅ 参数化配置 | ✅ 环境变量 |

### API接口对比

| 服务 | GET接口 | POST接口 | 特殊功能 |
|------|---------|----------|----------|
| **意图识别** | 3个 | 2个 | 配置热重载 |
| **SQL生成** | 4个 | 3个 | SQL验证 |
| **SQL执行** | 4个 | 2个 | 批量执行 |

## 🚀 部署架构

### 端口分配

```
意图识别服务: 8002
SQL生成服务: 8004
SQL执行服务: 8006
Ollama服务: 11434
PostgreSQL: 5432
```

### 容器化部署

```yaml
# 完整的docker-compose.yml
version: '3.8'
services:
  intent-service:
    build: ./services/intent-service
    ports: ["8002:8002"]
    depends_on: [ollama]
    
  sql-service:
    build: ./services/sql-service
    ports: ["8004:8004"]
    depends_on: [ollama]
    
  sql-execution-service:
    build: ./services/sql-execution-service
    ports: ["8006:8006"]
    depends_on: [postgres]
    
  ollama:
    image: ollama/ollama
    ports: ["11434:11434"]
    
  postgres:
    image: postgres:15
    ports: ["5432:5432"]
```

### 环境配置

```bash
# 意图识别服务
INTENT_HOST=0.0.0.0
INTENT_PORT=8002
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b

# SQL生成服务
SQL_HOST=0.0.0.0
SQL_PORT=8004
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b

# SQL执行服务
SQL_EXEC_HOST=0.0.0.0
SQL_EXEC_PORT=8006
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=postgres
```

## 📈 性能指标

### 响应时间对比

| 操作 | 意图识别 | SQL生成 | SQL执行 |
|------|----------|---------|----------|
| **简单查询** | 2-5秒 | 3-8秒 | 10-100毫秒 |
| **复杂查询** | 5-10秒 | 8-15秒 | 100-500毫秒 |
| **批量处理** | N/A | N/A | 200-1000毫秒 |

### 资源使用

| 服务 | CPU使用 | 内存使用 | 网络IO |
|------|---------|----------|--------|
| **意图识别** | 中等 | 中等 | 中等 |
| **SQL生成** | 中等 | 中等 | 中等 |
| **SQL执行** | 低 | 低 | 高 |

## 🔧 运维管理

### 统一部署脚本

```bash
# 部署所有服务
./scripts/deploy.sh dev

# 部署单个服务
./scripts/deploy.sh dev -s intent
./scripts/deploy.sh dev -s sql
./scripts/deploy.sh dev -s sql-exec

# 生产环境部署
./scripts/deploy.sh prod -b -d
```

### 健康检查

```bash
# 检查所有服务
curl http://localhost:8002/health  # 意图识别
curl http://localhost:8004/health  # SQL生成
curl http://localhost:8006/health  # SQL执行

# 批量健康检查
./scripts/health-check.sh
```

### 日志管理

```bash
# 查看服务日志
docker-compose logs intent-service
docker-compose logs sql-service
docker-compose logs sql-execution-service

# 统一日志收集
./scripts/log-collector.sh
```

## 🛡️ 安全架构

### 安全边界

```mermaid
graph TB
    subgraph "外部网络"
        A[客户端]
    end
    
    subgraph "DMZ区域"
        B[API网关]
        C[负载均衡器]
    end
    
    subgraph "应用网络"
        D[意图识别服务]
        E[SQL生成服务]
    end
    
    subgraph "数据网络"
        F[SQL执行服务]
        G[PostgreSQL数据库]
    end
    
    A --> B
    B --> C
    C --> D
    C --> E
    D --> F
    E --> F
    F --> G
```

### 安全措施

| 层级 | 安全措施 |
|------|----------|
| **网络层** | 防火墙、VPC隔离 |
| **应用层** | API认证、HTTPS |
| **数据层** | 数据库加密、访问控制 |
| **AI层** | 输入验证、输出过滤 |

## 📊 监控体系

### 服务监控

```yaml
# Prometheus监控配置
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'intent-service'
    static_configs:
      - targets: ['localhost:8002']
    metrics_path: '/metrics'
    
  - job_name: 'sql-service'
    static_configs:
      - targets: ['localhost:8004']
    metrics_path: '/metrics'
    
  - job_name: 'sql-execution-service'
    static_configs:
      - targets: ['localhost:8006']
    metrics_path: '/metrics'
```

### 告警规则

```yaml
# 告警规则示例
groups:
  - name: query-router-alerts
    rules:
      - alert: ServiceDown
        expr: up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.job }} is down"
          
      - alert: HighResponseTime
        expr: http_request_duration_seconds > 5
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High response time for {{ $labels.job }}"
```

## 🔄 扩展策略

### 水平扩展

```yaml
# Kubernetes部署示例
apiVersion: apps/v1
kind: Deployment
metadata:
  name: intent-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: intent-service
  template:
    metadata:
      labels:
        app: intent-service
    spec:
      containers:
      - name: intent-service
        image: intent-service:latest
        ports:
        - containerPort: 8002
---
apiVersion: v1
kind: Service
metadata:
  name: intent-service
spec:
  selector:
    app: intent-service
  ports:
  - port: 8002
    targetPort: 8002
  type: LoadBalancer
```

### 服务发现

```yaml
# Consul服务注册
consul:
  host: localhost
  port: 8500
  
services:
  intent-service:
    address: localhost
    port: 8002
    health_check: http://localhost:8002/health
    
  sql-service:
    address: localhost
    port: 8004
    health_check: http://localhost:8004/health
    
  sql-execution-service:
    address: localhost
    port: 8006
    health_check: http://localhost:8006/health
```

## 🎯 最佳实践

### 开发最佳实践

1. **服务独立性**: 每个服务独立开发、测试、部署
2. **接口标准化**: 统一的RESTful API设计
3. **配置外部化**: 使用环境变量管理配置
4. **日志标准化**: 统一的日志格式和级别

### 运维最佳实践

1. **容器化部署**: 使用Docker和Kubernetes
2. **自动化运维**: CI/CD流水线
3. **监控告警**: 完善的监控体系
4. **备份恢复**: 定期备份和灾难恢复

### 安全最佳实践

1. **最小权限**: 每个服务只授予必要权限
2. **网络隔离**: 不同网络层隔离
3. **数据加密**: 敏感数据加密存储
4. **安全审计**: 定期安全检查和审计

## 🚀 未来规划

### 短期目标 (1-3个月)

- [ ] 添加API网关统一入口
- [ ] 实现服务发现机制
- [ ] 完善监控和告警系统
- [ ] 添加性能指标收集

### 中期目标 (3-6个月)

- [ ] 支持Kubernetes部署
- [ ] 实现服务网格架构
- [ ] 添加更多LLM模型支持
- [ ] 实现多数据库支持

### 长期目标 (6-12个月)

- [ ] 支持多租户架构
- [ ] 实现事件驱动架构
- [ ] 添加机器学习优化
- [ ] 支持云原生部署

## 📞 技术支持

### 文档资源

- 📖 [意图识别服务文档](../services/intent-service/README.md)
- 📖 [SQL生成服务文档](../services/sql-service/README.md)
- 📖 [SQL执行服务文档](../services/sql-execution-service/README.md)
- 📖 [部署指南](../README.md)

### 联系方式

- 🐛 问题反馈: GitHub Issues
- 📧 技术支持: support@example.com
- 📚 开发文档: docs.example.com

---

**Query-Router三微服务架构** - 从自然语言到数据库执行的完整解决方案 🚀