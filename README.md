# 🚀 Query-Router 智能查询路由系统

## 📋 项目概述

Query-Router是一个基于LLM的智能查询路由系统，提供意图识别和SQL生成两大核心微服务，能够将自然语言查询智能转换为结构化操作。

### 🎯 核心功能

- **🎯 意图识别**: 智能识别用户查询意图，支持8种预定义意图类型
- **🗄️ SQL生成**: 根据自然语言生成符合PostgreSQL规范的SQL语句
- **⚡ SQL执行**: 在PostgreSQL数据库中执行SQL语句并返回结果
- **🔄 动态配置**: 支持配置热重载，无需重启服务即可更新
- **🐳 容器化部署**: 完整的Docker和Docker Compose支持
- **📊 监控健康**: 内置健康检查和服务监控

### 🏗️ 微服务架构

```
Query-Router/
├── services/
│   ├── intent-service/          # 意图识别微服务 (端口8002)
│   ├── sql-service/             # SQL生成微服务 (端口8004)
│   └── sql-execution-service/   # SQL执行微服务 (端口8006)
├── shared/                      # 共享资源
├── config/                      # 配置文件
├── docs/                        # 项目文档
└── scripts/                     # 测试脚本
```

## 🚀 快速开始

### 前置要求

- Python 3.8+
- Ollama服务运行在localhost:11434
- qwen3:8b模型已下载

### 安装Ollama模型

```bash
# 安装Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 下载qwen3:8b模型
ollama pull qwen3:8b

# 启动Ollama服务
ollama serve
```

### 启动服务

#### 方式1: 分别启动微服务

```bash
# 启动意图识别服务
cd services/intent-service
python main.py

# 启动SQL生成服务
cd services/sql-service
python main.py
```

#### 方式2: Docker Compose部署

```bash
# 意图识别服务
cd services/intent-service
docker-compose up -d

# SQL生成服务
cd services/sql-service
docker-compose up -d
```

### 🧪 快速测试

#### 测试意图识别服务
```bash
curl -X POST http://localhost:8002/classify \
  -H 'Content-Type: application/json' \
  -d '{"query":"我有一个建议"}'
```

#### 测试SQL生成服务
```bash
curl -X POST http://localhost:8004/generate \
  -H 'Content-Type: application/json' \
  -d '{"query":"查询所有用户"}'
```

## 📚 服务详情

### 🎯 意图识别服务 (端口8002)

**功能**: 智能识别用户查询意图

**支持的意图类型**:
- `question` - 问题询问
- `command` - 命令执行
- `request` - 服务请求
- `greeting` - 问候寒暄
- `farewell` - 告别结束
- `complaint` - 投诉抱怨
- `feedback` - 用户反馈
- `unknown` - 未知意图

**主要接口**:
- `POST /classify` - 意图分类
- `GET /intents` - 查看支持的意图
- `POST /intents/reload` - 重新加载配置

### 🗄️ SQL生成服务 (端口8004)

**功能**: 自然语言转PostgreSQL SQL

**支持的表结构**:
- `users` - 用户信息表
- `products` - 产品信息表
- `orders` - 订单信息表
- `categories` - 产品分类表
- `order_items` - 订单明细表

**主要接口**:
- `POST /generate` - 生成SQL语句
- `POST /validate` - 验证SQL语句
- `GET /schema` - 查看表结构
- `GET /rules` - 查看生成规则

## 🔧 配置管理

### 环境变量配置

复制配置模板并根据需要修改：

```bash
cp config/.env.example .env
```

### 意图识别服务配置

```bash
# 服务配置
INTENT_HOST=0.0.0.0
INTENT_PORT=8002

# Ollama配置
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b

# 意图配置
INTENT_CONFIG_PATH=intent_config.json
```

### SQL生成服务配置

```bash
# 服务配置
SQL_HOST=0.0.0.0
SQL_PORT=8004

# Ollama配置
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT=30
OLLAMA_MAX_TOKENS=500
OLLAMA_TEMPERATURE=0.1
OLLAMA_TOP_P=0.9

# SQL配置
SQL_CONFIG_PATH=sql_config.json
```

## 🐳 Docker部署

### 构建镜像

```bash
# 意图识别服务
cd services/intent-service
docker build -t intent-service .

# SQL生成服务
cd services/sql-service
docker build -t sql-service .
```

### 运行容器

```bash
# 意图识别服务
docker run -p 8002:8002 intent-service

# SQL生成服务
docker run -p 8004:8004 sql-service
```

### Docker Compose

```bash
# 意图识别服务
cd services/intent-service
docker-compose up -d

# SQL生成服务
cd services/sql-service
docker-compose up -d
```

## 📊 监控和健康检查

### 健康检查端点

```bash
# 意图识别服务
curl -X GET http://localhost:8002/health

# SQL生成服务
curl -X GET http://localhost:8004/health
```

### 服务信息端点

```bash
# 意图识别服务
curl -X GET http://localhost:8002/

# SQL生成服务
curl -X GET http://localhost:8004/
```

## 🧪 测试

### 运行测试脚本

```bash
# 意图识别测试
cd scripts
python test_classifier.py

# SQL生成测试
cd services/sql-service
python quick_test_sql.py

# 参数化配置测试
cd services/sql-service
python test_parameterized_config.py
```

### 测试覆盖率

- ✅ 意图识别准确性测试
- ✅ SQL生成语法测试
- ✅ 配置热重载测试
- ✅ 参数验证测试
- ✅ 健康检查测试

## 📁 项目结构

```
Query-Router/
├── services/                    # 微服务目录
│   ├── intent-service/         # 意图识别服务
│   │   ├── main.py             # 服务启动入口
│   │   ├── dynamic_config_server.py
│   │   ├── query_classifier/   # 意图分类器
│   │   ├── intent_config.json  # 意图配置
│   │   ├── requirements.txt    # 依赖文件
│   │   ├── Dockerfile         # Docker构建
│   │   ├── docker-compose.yml # Docker Compose
│   │   └── README.md          # 服务文档
│   └── sql-service/           # SQL生成服务
│       ├── main.py            # 服务启动入口
│       ├── sql_generator_server.py
│       ├── sql_config.json    # SQL配置
│       ├── requirements.txt   # 依赖文件
│       ├── Dockerfile        # Docker构建
│       ├── docker-compose.yml # Docker Compose
│       └── README.md         # 服务文档
├── shared/                    # 共享资源
│   └── requirements.txt       # 共享依赖
├── config/                    # 配置文件
│   └── .env.example          # 环境变量模板
├── docs/                      # 项目文档
│   ├── PARAMETERIZED_CONFIG.md
│   ├── SQL_GENERATOR_SERVICE.md
│   └── ...
├── scripts/                   # 测试脚本
│   ├── test_classifier.py
│   ├── test_ollama.py
│   └── ...
└── README.md                 # 项目说明
```

## 🎯 使用场景

### 1. 智能客服系统
- 识别用户查询意图
- 自动生成数据库查询语句
- 提供智能回复建议

### 2. 数据分析平台
- 自然语言数据查询
- 自动生成分析报表SQL
- 支持复杂聚合查询

### 3. 企业内部工具
- 员工自助数据查询
- 业务报表自动生成
- 智能数据检索

## 🚀 性能特性

- **🎯 高准确性**: 基于qwen3:8b模型，识别准确率高
- **⚡ 快速响应**: 平均响应时间10-20秒
- **🔄 热重载**: 配置更新无需重启服务
- **📈 可扩展**: 支持水平扩展和负载均衡
- **🛡️ 安全可靠**: 内置SQL注入防护和参数验证

## 🐛 故障排除

### 常见问题

1. **Ollama连接失败**
   ```bash
   # 检查Ollama服务状态
   curl http://localhost:11434/api/tags
   
   # 重启Ollama服务
   ollama serve
   ```

2. **端口冲突**
   ```bash
   # 修改服务端口
   export INTENT_PORT=8003
   export SQL_PORT=8005
   ```

3. **模型未下载**
   ```bash
   # 下载所需模型
   ollama pull qwen3:8b
   ```

## 📋 待解决问题

### 🔴 高优先级

- **服务发现机制**: 当前服务地址硬编码在配置中，需要引入 Consul/etcd 实现动态服务发现
- **熔断机制**: API网关缺少熔断器，单点故障可能导致级联崩溃

### 🟡 中优先级

- **配置中心**: 建议引入 Apollo/Nacos 统一管理配置
- **API版本控制**: 已完成 `/api/v1/` 版本前缀
- **统一日志**: 已完成结构化 JSON 日志
- **请求限流**: 已完成基于令牌桶的限流保护

### 🟢 低优先级

- **链路追踪**: 已创建独立监控服务，集成 Jaeger/Zipkin

## 📞 技术支持

- 📖 查看服务文档: `services/*/README.md`
- 🧪 运行测试脚本: `scripts/test_*.py`
- 🔍 检查健康状态: `GET /health`
- 📊 查看服务信息: `GET /`

## 🎉 贡献

欢迎提交Issue和Pull Request来改进项目！

## 📄 许可证

MIT License