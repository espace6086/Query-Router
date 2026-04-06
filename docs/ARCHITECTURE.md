# 🏗️ Query-Router 系统架构文档

## 📋 架构概述

Query-Router采用微服务架构，将系统拆分为两个独立的核心服务，每个服务都可以独立部署、扩展和维护。

### 🎯 设计原则

- **🔧 单一职责**: 每个微服务专注于特定功能
- **🚀 独立部署**: 服务可以独立开发、测试和部署
- **📈 可扩展性**: 支持水平扩展和负载均衡
- **🛡️ 故障隔离**: 单个服务故障不影响整体系统
- **🔄 松耦合**: 服务间通过API接口通信

## 🏛️ 系统架构图

```mermaid
graph TB
    subgraph "客户端层"
        A[Web应用] --> B[移动应用]
        B --> C[API客户端]
    end
    
    subgraph "网关层"
        D[负载均衡器]
        E[API网关]
    end
    
    subgraph "服务层"
        F[意图识别服务<br/>端口8002]
        G[SQL生成服务<br/>端口8004]
    end
    
    subgraph "AI层"
        H[Ollama服务<br/>端口11434]
        I[qwen3:8b模型]
    end
    
    subgraph "配置层"
        J[意图配置文件]
        K[SQL配置文件]
        L[环境变量]
    end
    
    subgraph "基础设施层"
        M[Docker容器]
        N[监控系统]
        O[日志系统]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    E --> G
    F --> H
    G --> H
    H --> I
    F --> J
    G --> K
    F --> L
    G --> L
    F --> M
    G --> M
    F --> N
    G --> N
    F --> O
    G --> O
```

## 🎯 意图识别服务架构

### 服务组件
```
intent-service/
├── main.py                    # 服务启动入口
├── dynamic_config_server.py   # 动态配置HTTP服务器
├── ollama_server.py          # Ollama集成服务器
├── config_manager.py         # 配置管理工具
└── query_classifier/         # 意图分类器模块
    ├── __init__.py
    ├── classifier.py          # 核心分类逻辑
    ├── intent_config.py       # 意图配置管理
    ├── llm_providers.py       # LLM提供商抽象
    ├── models.py             # 数据模型
    └── ollama_provider.py     # Ollama具体实现
```

### 技术栈
- **Web框架**: Python内置HTTP服务器
- **LLM集成**: Ollama + qwen3:8b
- **配置管理**: JSON + 热重载
- **容器化**: Docker + Docker Compose

### 核心功能
1. **意图分类**: 基于LLM的智能意图识别
2. **动态配置**: 支持运行时配置更新
3. **多提供商**: 抽象的LLM提供商接口
4. **健康监控**: 内置健康检查和监控

### API接口
| 方法 | 路径 | 功能 | 响应时间 |
|------|------|------|----------|
| GET | `/` | 服务信息 | <10ms |
| GET | `/health` | 健康检查 | <10ms |
| GET | `/intents` | 意图列表 | <10ms |
| POST | `/classify` | 意图分类 | 5-15s |
| POST | `/intents/reload` | 配置重载 | <100ms |

## 🗄️ SQL生成服务架构

### 服务组件
```
sql-service/
├── main.py                    # 服务启动入口
├── sql_generator_server.py    # SQL生成HTTP服务器
├── quick_test_sql.py         # 快速测试脚本
└── test_parameterized_config.py # 参数化配置测试
```

### 技术栈
- **Web框架**: Python内置HTTP服务器
- **LLM集成**: Ollama + qwen3:8b
- **SQL解析**: 自定义PostgreSQL语法验证
- **配置管理**: JSON + 参数化配置

### 核心功能
1. **SQL生成**: 自然语言转PostgreSQL SQL
2. **语法验证**: PostgreSQL语法检查和安全验证
3. **参数化配置**: 灵活的LLM参数配置
4. **表结构管理**: 动态数据库表结构配置

### API接口
| 方法 | 路径 | 功能 | 响应时间 |
|------|------|------|----------|
| GET | `/` | 服务信息 | <10ms |
| GET | `/health` | 健康检查 | <10ms |
| GET | `/schema` | 表结构信息 | <10ms |
| GET | `/rules` | SQL生成规则 | <10ms |
| POST | `/generate` | 生成SQL | 10-20s |
| POST | `/validate` | 验证SQL | <100ms |
| POST | `/reload` | 配置重载 | <100ms |

## 🔄 数据流架构

### 意图识别流程
```mermaid
sequenceDiagram
    participant C as 客户端
    participant I as 意图识别服务
    participant O as Ollama服务
    participant Q as qwen3:8b模型
    
    C->>I: POST /classify {query}
    I->>I: 加载意图配置
    I->>I: 构建系统提示词
    I->>O: 发送请求到Ollama
    O->>Q: LLM推理
    Q->>O: 返回意图结果
    O->>I: 返回响应
    I->>I: 解析和验证结果
    I->>C: 返回意图分类结果
```

### SQL生成流程
```mermaid
sequenceDiagram
    participant C as 客户端
    participant S as SQL生成服务
    participant O as Ollama服务
    participant Q as qwen3:8b模型
    
    C->>S: POST /generate {query}
    S->>S: 加载表结构配置
    S->>S: 构建SQL提示词
    S->>O: 发送请求到Ollama
    O->>Q: LLM推理
    Q->>O: 返回SQL语句
    O->>S: 返回响应
    S->>S: 解析和验证SQL
    S->>C: 返回SQL生成结果
```

## 🔧 配置架构

### 配置层次
```
配置系统
├── 环境变量 (最高优先级)
├── 命令行参数
├── 配置文件
└── 默认值 (最低优先级)
```

### 配置文件结构
```
config/
├── .env.example           # 环境变量模板
├── intent_config.json     # 意图配置
└── sql_config.json        # SQL配置
```

### 热重载机制
1. 修改配置文件
2. 调用重载API
3. 服务重新加载配置
4. 新配置立即生效

## 🐳 容器化架构

### Docker镜像层次
```mermaid
graph LR
    A[Python 3.12-slim] --> B[系统依赖]
    B --> C[Python依赖]
    C --> D[应用代码]
    D --> E[配置文件]
    E --> F[启动脚本]
```

### 容器编排
```yaml
# 每个服务独立的docker-compose.yml
services:
  intent-service:
    build: .
    ports: ["8002:8002"]
    depends_on: [ollama]
    
  sql-service:
    build: .
    ports: ["8004:8004"]
    depends_on: [ollama]
    
  ollama:
    image: ollama/ollama
    ports: ["11434:11434"]
```

## 📊 监控架构

### 健康检查
- **服务级别**: HTTP健康检查端点
- **容器级别**: Docker健康检查
- **依赖级别**: Ollama连接检查

### 监控指标
- **响应时间**: API接口响应时间
- **成功率**: 请求成功率统计
- **资源使用**: CPU、内存使用率
- **错误率**: 错误请求统计

### 日志架构
```
日志系统
├── 应用日志 (服务内部)
├── 访问日志 (HTTP请求)
├── 错误日志 (异常信息)
└── 审计日志 (配置变更)
```

## 🚀 部署架构

### 部署环境
```mermaid
graph TB
    subgraph "开发环境"
        A[本地Python环境]
        B[本地Ollama]
    end
    
    subgraph "测试环境"
        C[Docker容器]
        D[独立Ollama容器]
    end
    
    subgraph "生产环境"
        E[Docker Compose]
        F[负载均衡]
        G[监控告警]
    end
    
    A --> C
    C --> E
    B --> D
    D --> E
```

### 部署策略
1. **开发环境**: 直接Python运行
2. **测试环境**: 单个Docker容器
3. **生产环境**: Docker Compose编排

## 🔒 安全架构

### 安全措施
- **输入验证**: 严格的参数验证
- **SQL注入防护**: 参数化查询生成
- **访问控制**: 可配置的访问限制
- **容器安全**: 非root用户运行

### 数据安全
- **敏感信息**: 环境变量管理
- **配置保护**: 只读配置挂载
- **通信安全**: 内部服务通信

## 📈 性能架构

### 性能优化
- **连接池**: HTTP连接复用
- **缓存机制**: 配置文件缓存
- **异步处理**: 非阻塞请求处理
- **资源限制**: 内存和CPU限制

### 扩展策略
- **水平扩展**: 多实例部署
- **负载均衡**: 请求分发
- **缓存层**: Redis缓存（可选）
- **CDN**: 静态资源加速

## 🔄 运维架构

### 自动化部署
```bash
# 一键部署脚本
./scripts/deploy.sh [环境] [选项]

# 支持的环境
dev    # 开发环境
test   # 测试环境  
prod   # 生产环境
```

### 运维工具
- **部署脚本**: 自动化部署
- **健康检查**: 服务状态监控
- **日志收集**: 集中日志管理
- **配置管理**: 动态配置更新

## 🎯 未来架构演进

### 短期规划
- **API网关**: 统一入口管理
- **服务发现**: 动态服务注册
- **配置中心**: 集中配置管理
- **监控告警**: 完善监控体系

### 长期规划
- **微服务网格**: Service Mesh
- **事件驱动**: 异步消息队列
- **多模型支持**: 更多LLM模型
- **多数据库支持**: 扩展数据库类型

## 📞 架构支持

### 技术文档
- 📖 [服务文档](../services/*/README.md)
- 🔧 [配置指南](PARAMETERIZED_CONFIG.md)
- 🚀 [部署指南](../README.md)

### 联系方式
- 🐛 问题反馈: GitHub Issues
- 📧 技术支持: 项目维护者
- 📚 文档更新: 贡献指南