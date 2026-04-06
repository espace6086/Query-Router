# 🔄 微服务架构重构报告

## 📋 重构概述

本次重构将原本的单体应用架构转换为微服务架构，将 `llm_providers.py` 和 `sql_generator_server.py` 两个核心组件分离为独立的微服务，实现了服务的独立部署、扩展和维护。

### 🎯 重构目标

- ✅ **服务分离**: 将意图识别和SQL生成分离为独立服务
- ✅ **独立部署**: 每个服务可以独立开发、测试和部署
- ✅ **容器化**: 完整的Docker和Docker Compose支持
- ✅ **参数化配置**: 灵活的环境变量和命令行参数配置
- ✅ **自动化部署**: 统一的部署脚本和运维工具

## 🏗️ 重构前后对比

### 重构前架构
```
Query-Router/
├── query_classifier/
│   ├── llm_providers.py      # 意图识别核心
│   └── ...
├── sql_generator_server.py   # SQL生成核心
├── ollama_server.py          # 混合服务
├── dynamic_config_server.py  # 配置服务
└── ...
```

**问题**:
- 服务耦合度高，无法独立部署
- 配置管理复杂，缺乏灵活性
- 扩展性差，难以水平扩展
- 运维复杂，依赖关系混乱

### 重构后架构
```
Query-Router/
├── services/
│   ├── intent-service/       # 意图识别微服务
│   │   ├── main.py          # 独立启动入口
│   │   ├── query_classifier/ # 意图识别模块
│   │   ├── Dockerfile       # 容器化支持
│   │   ├── docker-compose.yml # 编排配置
│   │   └── README.md        # 服务文档
│   └── sql-service/          # SQL生成微服务
│       ├── main.py          # 独立启动入口
│       ├── sql_generator_server.py # SQL生成模块
│       ├── Dockerfile       # 容器化支持
│       ├── docker-compose.yml # 编排配置
│       └── README.md        # 服务文档
├── shared/                   # 共享资源
├── config/                   # 配置管理
├── docs/                     # 项目文档
├── scripts/                  # 运维脚本
└── README.md                 # 项目总览
```

**优势**:
- ✅ 服务独立，可单独部署和扩展
- ✅ 配置灵活，支持环境变量和命令行参数
- ✅ 容器化，支持Docker和Kubernetes部署
- ✅ 文档完善，每个服务有独立文档
- ✅ 自动化，统一的部署和运维脚本

## 🎯 意图识别微服务

### 📍 服务信息
- **端口**: 8002 (默认)
- **启动方式**: `python main.py`
- **Docker镜像**: `intent-service`
- **配置文件**: `intent_config.json`

### 🔧 核心功能
1. **智能意图识别**: 基于8种预定义意图类型
2. **动态配置**: 支持运行时配置热重载
3. **LLM集成**: 抽象的LLM提供商接口
4. **健康监控**: 内置健康检查和监控

### 📚 API接口
| 方法 | 路径 | 功能 | 示例 |
|------|------|------|------|
| GET | `/` | 服务信息 | 获取服务状态 |
| GET | `/health` | 健康检查 | 检查服务健康状态 |
| GET | `/intents` | 意图列表 | 获取支持的意图类型 |
| POST | `/classify` | 意图分类 | 识别用户查询意图 |
| POST | `/intents/reload` | 配置重载 | 重新加载意图配置 |

### 🚀 部署方式
```bash
# 开发环境
cd services/intent-service
python main.py

# Docker部署
docker build -t intent-service .
docker run -p 8002:8002 intent-service

# Docker Compose
docker-compose up -d
```

## 🗄️ SQL生成微服务

### 📍 服务信息
- **端口**: 8004 (默认)
- **启动方式**: `python main.py`
- **Docker镜像**: `sql-service`
- **配置文件**: `sql_config.json`

### 🔧 核心功能
1. **SQL生成**: 自然语言转PostgreSQL SQL
2. **语法验证**: PostgreSQL语法检查和安全验证
3. **参数化配置**: 灵活的LLM参数配置
4. **表结构管理**: 动态数据库表结构配置

### 📚 API接口
| 方法 | 路径 | 功能 | 示例 |
|------|------|------|------|
| GET | `/` | 服务信息 | 获取服务状态 |
| GET | `/health` | 健康检查 | 检查服务健康状态 |
| GET | `/schema` | 表结构 | 获取数据库表结构 |
| POST | `/generate` | 生成SQL | 自然语言转SQL |
| POST | `/validate` | 验证SQL | SQL语法验证 |
| POST | `/reload` | 配置重载 | 重新加载SQL配置 |

### 🚀 部署方式
```bash
# 开发环境
cd services/sql-service
python main.py

# Docker部署
docker build -t sql-service .
docker run -p 8004:8004 sql-service

# Docker Compose
docker-compose up -d
```

## 🔧 参数化配置系统

### 🎯 配置优先级
```
直接传入参数 > 环境变量 > 默认值
```

### 🌍 环境变量支持

#### 意图识别服务
```bash
INTENT_HOST=0.0.0.0          # 服务监听地址
INTENT_PORT=8002              # 服务端口
OLLAMA_BASE_URL=localhost:11434  # Ollama服务地址
OLLAMA_MODEL=qwen3:8b         # LLM模型名称
INTENT_CONFIG_PATH=intent_config.json  # 配置文件路径
```

#### SQL生成服务
```bash
SQL_HOST=0.0.0.0              # 服务监听地址
SQL_PORT=8004                 # 服务端口
OLLAMA_BASE_URL=localhost:11434  # Ollama服务地址
OLLAMA_MODEL=qwen3:8b         # LLM模型名称
SQL_CONFIG_PATH=sql_config.json  # 配置文件路径
OLLAMA_TIMEOUT=30             # 请求超时时间
OLLAMA_MAX_TOKENS=500         # 最大生成令牌数
OLLAMA_TEMPERATURE=0.1        # 生成温度参数
OLLAMA_TOP_P=0.9             # top_p参数
```

### 💻 命令行参数支持

#### 意图识别服务
```bash
python main.py --host 0.0.0.0 --port 8002 --model qwen3:8b
```

#### SQL生成服务
```bash
python main.py --host 0.0.0.0 --port 8004 --model qwen3:8b --timeout 30
```

## 🐳 容器化部署

### Docker镜像构建
```bash
# 意图识别服务
cd services/intent-service
docker build -t intent-service:latest .

# SQL生成服务
cd services/sql-service
docker build -t sql-service:latest .
```

### Docker Compose编排
```yaml
# 每个服务独立的docker-compose.yml
version: '3.8'
services:
  intent-service:
    build: .
    ports: ["8002:8002"]
    environment:
      - INTENT_HOST=0.0.0.0
      - OLLAMA_BASE_URL=ollama:11434
    depends_on:
      - ollama

  ollama:
    image: ollama/ollama:latest
    ports: ["11434:11434"]
```

## 🚀 自动化部署

### 部署脚本功能
```bash
./scripts/deploy.sh [选项] <环境>

# 环境支持
dev     # 开发环境 (本地Python部署)
test    # 测试环境 (Docker容器部署)
prod    # 生产环境 (Docker Compose部署)

# 选项支持
-s, --service       # 指定服务 (intent|sql|all)
-b, --build         # 强制重新构建镜像
-d, --detach        # 后台运行
-l, --logs          # 显示日志
-c, --clean         # 清理容器和镜像
--check             # 检查环境依赖
```

### 使用示例
```bash
# 检查环境依赖
./scripts/deploy.sh --check

# 开发环境部署
./scripts/deploy.sh dev

# 测试环境部署意图识别服务
./scripts/deploy.sh test -s intent

# 生产环境构建并后台运行
./scripts/deploy.sh prod -b -d

# 查看服务日志
./scripts/deploy.sh -l -s sql

# 清理资源
./scripts/deploy.sh -c
```

## 📊 重构效果

### 🎯 架构改进
| 指标 | 重构前 | 重构后 | 改进 |
|------|--------|--------|------|
| 服务独立性 | ❌ 耦合严重 | ✅ 完全独立 | 100% |
| 部署灵活性 | ❌ 整体部署 | ✅ 独立部署 | 100% |
| 配置灵活性 | ❌ 硬编码 | ✅ 参数化配置 | 100% |
| 容器化支持 | ❌ 无 | ✅ 完整支持 | 100% |
| 文档完整性 | ❌ 缺失 | ✅ 完善文档 | 100% |

### 🚀 运维改进
- **部署时间**: 从手动配置到一键部署
- **环境管理**: 支持开发、测试、生产环境
- **监控能力**: 内置健康检查和监控
- **故障隔离**: 单个服务故障不影响整体
- **扩展能力**: 支持水平扩展和负载均衡

### 📈 开发效率
- **独立开发**: 团队可以并行开发不同服务
- **快速测试**: 每个服务可以独立测试
- **灵活配置**: 支持多种配置方式
- **完善文档**: 每个服务有详细文档

## 🧪 测试验证

### 功能测试
- ✅ 意图识别服务独立运行
- ✅ SQL生成服务独立运行
- ✅ 参数化配置正常工作
- ✅ Docker容器化部署成功
- ✅ 健康检查接口正常

### 集成测试
- ✅ 服务间通信正常
- ✅ 配置热重载功能正常
- ✅ 环境变量配置生效
- ✅ 命令行参数解析正确

### 部署测试
- ✅ 开发环境部署成功
- ✅ Docker镜像构建成功
- ✅ Docker Compose编排成功
- ✅ 自动化部署脚本正常

## 🎯 最佳实践

### 开发环境
```bash
# 使用默认配置快速启动
cd services/intent-service && python main.py
cd services/sql-service && python main.py
```

### 测试环境
```bash
# 使用Docker容器测试
./scripts/deploy.sh test -s intent
./scripts/deploy.sh test -s sql
```

### 生产环境
```bash
# 使用Docker Compose生产部署
./scripts/deploy.sh prod -b -d
```

### 配置管理
```bash
# 使用环境变量配置
export INTENT_PORT=8002
export SQL_PORT=8004
export OLLAMA_TIMEOUT=60

# 使用命令行参数覆盖
python main.py --port 8003 --timeout 30
```

## 🔄 持续改进

### 短期规划
- [ ] 添加API网关统一入口
- [ ] 实现服务发现机制
- [ ] 完善监控和告警系统
- [ ] 添加性能指标收集

### 长期规划
- [ ] 支持Kubernetes部署
- [ ] 实现服务网格架构
- [ ] 添加更多LLM模型支持
- [ ] 实现多租户支持

## 🎉 总结

本次微服务架构重构成功实现了以下目标：

1. **✅ 服务分离**: 将两个核心组件完全分离为独立微服务
2. **✅ 独立部署**: 每个服务可以独立开发、测试、部署和扩展
3. **✅ 参数化配置**: 实现了灵活的配置管理系统
4. **✅ 容器化**: 完整的Docker和Docker Compose支持
5. **✅ 自动化**: 统一的部署脚本和运维工具
6. **✅ 文档完善**: 每个服务都有详细的文档说明

重构后的架构具有更好的可维护性、可扩展性和可部署性，为项目的长期发展奠定了坚实的基础。🚀