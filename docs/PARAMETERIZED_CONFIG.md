# 🔧 SQL生成器参数化配置指南

## 📋 概述

SQL生成智能体微服务已完全参数化，支持多种配置方式，提供灵活的部署和定制选项。

## 🎯 配置优先级

配置参数的优先级顺序：
```
直接传入参数 > 环境变量 > 默认值
```

## 🌍 环境变量配置

### 服务配置
```bash
export SQL_HOST=0.0.0.0          # 服务监听地址
export SQL_PORT=8004              # 服务端口
```

### Ollama LLM配置
```bash
export OLLAMA_BASE_URL=localhost:11434    # Ollama服务地址
export OLLAMA_MODEL=qwen3:8b              # LLM模型名称
export OLLAMA_TIMEOUT=30                  # 请求超时时间(秒)
export OLLAMA_MAX_TOKENS=500               # 最大生成令牌数
export OLLAMA_TEMPERATURE=0.1              # 生成温度参数(0-2)
export OLLAMA_TOP_P=0.9                   # top_p参数(0-1)
```

### SQL生成器配置
```bash
export SQL_CONFIG_PATH=sql_config.json     # 配置文件路径
```

## 💻 命令行参数

### 基本用法
```bash
python sql_generator_server.py [选项]
```

### 可用选项
```bash
--host HOST                    # 服务监听地址 (环境变量: SQL_HOST)
--port PORT                    # 服务端口 (环境变量: SQL_PORT)
--ollama-url OLLAMA_URL        # Ollama服务地址 (环境变量: OLLAMA_BASE_URL)
--model MODEL                  # LLM模型名称 (环境变量: OLLAMA_MODEL)
--config CONFIG                # 配置文件路径 (环境变量: SQL_CONFIG_PATH)
--timeout TIMEOUT              # Ollama请求超时时间 (环境变量: OLLAMA_TIMEOUT)
--max-tokens MAX_TOKENS        # 最大生成令牌数 (环境变量: OLLAMA_MAX_TOKENS)
--temperature TEMPERATURE      # 生成温度参数 (环境变量: OLLAMA_TEMPERATURE)
--top-p TOP_P                  # top_p参数 (环境变量: OLLAMA_TOP_P)
```

## 🚀 使用示例

### 1. 默认配置启动
```bash
python sql_generator_server.py
```

### 2. 使用命令行参数
```bash
python sql_generator_server.py \
  --host 127.0.0.1 \
  --port 8005 \
  --model qwen3:8b \
  --timeout 15 \
  --max-tokens 800
```

### 3. 使用环境变量
```bash
# 设置环境变量
export SQL_HOST=127.0.0.1
export SQL_PORT=8005
export OLLAMA_TIMEOUT=15
export OLLAMA_MAX_TOKENS=800

# 启动服务
python sql_generator_server.py
```

### 4. 混合配置（命令行 + 环境变量）
```bash
# 设置环境变量
export OLLAMA_BASE_URL=custom-ollama:11434
export OLLAMA_TIMEOUT=30

# 命令行参数会覆盖环境变量
python sql_generator_server.py \
  --host 127.0.0.1 \
  --port 8005 \
  --model custom-model
```

## 🔧 代码中使用

### 1. 默认配置
```python
from sql_generator_server import SQLGenerator

generator = SQLGenerator()
```

### 2. 直接参数配置
```python
generator = SQLGenerator(
    base_url='custom-ollama:11434',
    model='custom-model',
    config_path='custom_config.json',
    timeout=45,
    max_tokens=800,
    temperature=0.3,
    top_p=0.7
)
```

### 3. 混合配置
```python
# 先设置环境变量
import os
os.environ['OLLAMA_BASE_URL'] = 'env-ollama:11434'
os.environ['OLLAMA_TIMEOUT'] = '60'

# 直接参数会覆盖环境变量
generator = SQLGenerator(
    model='direct-model',  # 覆盖环境变量
    # 其他参数使用环境变量或默认值
)
```

## 📝 配置文件

### .env 文件示例
```bash
# 复制 .env.example 为 .env
cp .env.example .env

# 编辑 .env 文件
vim .env
```

### .env 内容
```bash
SQL_HOST=0.0.0.0
SQL_PORT=8004
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT=30
OLLAMA_MAX_TOKENS=500
OLLAMA_TEMPERATURE=0.1
OLLAMA_TOP_P=0.9
SQL_CONFIG_PATH=sql_config.json
```

## 🔍 参数验证

### 自动验证规则
- **超时时间**: 必须大于0
- **最大令牌数**: 必须大于0
- **温度参数**: 必须在0-2之间
- **top_p参数**: 必须在0-1之间
- **字符串参数**: 不能为空或仅包含空白字符

### 验证示例
```python
# 这些配置会抛出ValueError
SQLGenerator(timeout=-1)                    # 负数超时
SQLGenerator(max_tokens=0)                  # 零令牌数
SQLGenerator(temperature=3)                 # 超出范围
SQLGenerator(top_p=1.5)                     # 超出范围
SQLGenerator(base_url='')                   # 空地址
SQLGenerator(model='')                      # 空模型名
SQLGenerator(config_path='')                # 空配置路径
```

## 🧪 测试配置

### 运行参数化配置测试
```bash
python test_parameterized_config.py
```

### 测试内容
1. ✅ 默认配置测试
2. ✅ 环境变量配置测试
3. ✅ 直接参数配置测试
4. ✅ 参数优先级测试
5. ✅ 参数验证测试
6. ✅ 实际SQL生成测试

## 📊 配置效果

### 启动日志示例
```bash
🚀 启动SQL生成智能体微服务
📍 命令行参数: {'host': '127.0.0.1', 'port': 8005, 'model': 'qwen3:8b', 'timeout': 15}
🌍 环境变量:
   OLLAMA_BASE_URL=localhost:11434
   SQL_CONFIG_PATH=sql_config.json
✅ SQL生成器加载配置: sql_config.json
🔧 SQL生成器配置:
   Ollama地址: localhost:11434
   模型: qwen3:8b
   配置文件: sql_config.json
   超时时间: 15s
   最大令牌: 500
🚀 SQL生成智能体微服务启动成功!
📍 服务地址: http://127.0.0.1:8005
```

## 🎯 最佳实践

### 1. 开发环境
```bash
# 使用默认配置，快速启动
python sql_generator_server.py
```

### 2. 测试环境
```bash
# 使用环境变量，统一配置
export SQL_PORT=8004
export OLLAMA_TIMEOUT=10
python sql_generator_server.py
```

### 3. 生产环境
```bash
# 使用命令行参数，明确指定
python sql_generator_server.py \
  --host 0.0.0.0 \
  --port 8004 \
  --ollama-url production-ollama:11434 \
  --model qwen3:8b \
  --timeout 60 \
  --max-tokens 1000
```

### 4. 容器化部署
```dockerfile
# Dockerfile
ENV SQL_HOST=0.0.0.0
ENV SQL_PORT=8004
ENV OLLAMA_BASE_URL=ollama:11434
ENV OLLAMA_MODEL=qwen3:8b
ENV OLLAMA_TIMEOUT=30

CMD ["python", "sql_generator_server.py"]
```

## 🔄 配置热重载

虽然SQL生成器参数需要重启服务才能生效，但数据库表结构配置支持热重载：

```bash
curl -X POST http://localhost:8004/reload
```

## 🎉 总结

SQL生成器现在支持：

1. **🎯 灵活配置**: 3种配置方式（默认值、环境变量、直接参数）
2. **🏆 优先级控制**: 明确的参数优先级规则
3. **🔍 自动验证**: 完整的参数验证机制
4. **💻 命令行支持**: 丰富的命令行选项
5. **🌍 环境变量**: 适合容器化部署
6. **🧪 测试覆盖**: 完整的配置测试

这使得SQL生成器能够适应各种部署环境和使用场景！