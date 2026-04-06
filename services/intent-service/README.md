# 🎯 意图识别智能体微服务

## 📋 服务概述

基于LLM的意图识别微服务，能够智能识别用户输入的意图类型，支持动态配置和热重载。

### 🚀 快速启动

#### 方式1: 直接运行
```bash
python main.py
```

#### 方式2: 命令行参数
```bash
python main.py --host 0.0.0.0 --port 8002 --model qwen3:8b
```

#### 方式3: Docker部署
```bash
# 构建镜像
docker build -t intent-service .

# 运行容器
docker run -p 8002:8002 intent-service
```

#### 方式4: Docker Compose
```bash
docker-compose up -d
```

### 🌍 环境变量配置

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

### 📚 API接口

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| GET | `/intents` | 支持的意图类型 |
| POST | `/classify` | 意图分类 |
| POST | `/intents/reload` | 重新加载配置 |

### 🔧 配置管理

#### 查看当前意图配置
```bash
curl -X GET http://localhost:8002/intents
```

#### 意图分类
```bash
curl -X POST http://localhost:8002/classify \
  -H 'Content-Type: application/json' \
  -d '{"query":"我有一个建议"}'
```

#### 重新加载配置
```bash
curl -X POST http://localhost:8002/intents/reload
```

### 📁 目录结构

```
intent-service/
├── main.py                 # 服务启动入口
├── dynamic_config_server.py # 动态配置服务器
├── ollama_server.py        # Ollama集成服务器
├── config_manager.py       # 配置管理工具
├── query_classifier/       # 意图分类器模块
│   ├── __init__.py
│   ├── classifier.py
│   ├── intent_config.py
│   ├── llm_providers.py
│   ├── models.py
│   └── ollama_provider.py
├── intent_config.json      # 意图配置文件
├── requirements.txt        # Python依赖
├── Dockerfile             # Docker镜像构建
├── docker-compose.yml     # Docker Compose配置
└── README.md              # 服务文档
```

### 🧪 测试

#### 健康检查
```bash
curl -X GET http://localhost:8002/health
```

#### 意图识别测试
```bash
# 测试问题意图
curl -X POST http://localhost:8002/classify \
  -H 'Content-Type: application/json' \
  -d '{"query":"今天天气怎么样？"}'

# 测试反馈意图
curl -X POST http://localhost:8002/classify \
  -H 'Content-Type: application/json' \
  -d '{"query":"我有一个建议"}'

# 测试投诉意图
curl -X POST http://localhost:8002/classify \
  -H 'Content-Type: application/json' \
  -d '{"query":"我要投诉这个产品"}'
```

### 🎯 支持的意图类型

- **question** - 问题（用户在询问信息、寻求答案）
- **command** - 命令（用户要求执行特定操作）
- **request** - 请求（用户请求某种服务或帮助）
- **greeting** - 问候（打招呼、寒暄）
- **farewell** - 告别（再见、结束对话）
- **complaint** - 投诉（用户表达不满或抱怨）
- **feedback** - 用户反馈（用户提供建议或意见）
- **unknown** - 未知意图（无法明确分类）

### 🔄 动态配置

服务支持动态配置更新，无需重启即可添加新的意图类型：

1. 修改 `intent_config.json` 文件
2. 调用 `/intents/reload` 接口
3. 新意图立即生效

### 📊 监控

#### 健康检查端点
```json
{
  "status": "healthy",
  "ollama_connected": true,
  "model": "qwen3:8b",
  "version": "1.0.0",
  "timestamp": "2026-04-03 00:20:00"
}
```

#### 服务信息端点
```json
{
  "service": "意图识别智能体微服务",
  "version": "1.0.0",
  "status": "running",
  "model": "qwen3:8b",
  "description": "基于LLM的意图识别服务",
  "intent_count": 8
}
```

### 🐛 故障排除

#### 常见问题

1. **Ollama连接失败**
   - 检查Ollama服务是否运行
   - 验证 `OLLAMA_BASE_URL` 配置

2. **配置文件错误**
   - 检查 `intent_config.json` 格式
   - 查看服务日志获取详细错误信息

3. **端口冲突**
   - 修改 `INTENT_PORT` 环境变量
   - 检查端口是否被其他服务占用

### 🚀 部署建议

#### 生产环境配置
```bash
# 设置生产环境变量
export INTENT_HOST=0.0.0.0
export INTENT_PORT=8002
export OLLAMA_BASE_URL=production-ollama:11434
export OLLAMA_MODEL=qwen3:8b

# 启动服务
python main.py
```

#### 容器化部署
```bash
# 使用Docker Compose
docker-compose -f docker-compose.yml up -d

# 查看日志
docker-compose logs -f intent-service
```

### 📞 支持

如有问题，请查看：
1. 服务日志
2. 健康检查端点
3. 配置文件格式