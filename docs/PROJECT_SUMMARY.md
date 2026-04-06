# Query分类器微服务

基于微服务架构的Query意图识别系统，支持LLM大语言模型集成。

## 🎯 项目概述

这是您要求构建的意图识别系统的第一个模块 - Query分类器。该模块采用微服务架构，使用Python开发，支持接入LLM大语言模型进行智能意图识别。

## 📁 项目结构

```
Query-Router/
├── query_classifier/           # 核心分类器模块（FastAPI版本）
│   ├── __init__.py
│   ├── main.py                # FastAPI主服务
│   ├── models.py              # 数据模型定义
│   ├── classifier.py          # 分类器核心逻辑
│   ├── llm_providers.py       # LLM提供商（OpenAI、Claude等）
│   └── config.py              # 配置管理
├── simple_server.py           # 简化版HTTP服务（已测试可用）
├── test_simple.py             # 简化版功能测试
├── requirements.txt           # 依赖包列表
├── .env.example              # 环境变量示例
├── README.md                 # 项目文档
└── rasa/                     # Rasa框架（已部署）
```

## 🚀 快速开始

### 1. 运行简化版服务（推荐）

```bash
# 启动服务
python simple_server.py

# 服务将在 http://localhost:8000 启动
```

### 2. 运行完整版服务（需要配置环境）

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的API密钥

# 启动服务
python run_server.py
```

## 📡 API接口

### 基础信息接口

- `GET /` - 服务信息
- `GET /health` - 健康检查
- `GET /intents` - 支持的意图类型

### 核心功能接口

- `POST /classify` - 意图分类

#### 请求示例
```bash
curl -X POST http://localhost:8000/classify \
  -H 'Content-Type: application/json' \
  -d '{"query": "你好"}'
```

#### 响应示例
```json
{
  "success": true,
  "result": {
    "intent": "greeting",
    "confidence": 0.8,
    "explanation": "匹配到关键词: 你好",
    "entities": []
  },
  "processing_time": 0.000003
}
```

## 🎭 支持的意图类型

| 意图类型 | 描述 | 示例 |
|---------|------|------|
| `question` | 问题 | "今天天气怎么样？" |
| `command` | 命令 | "执行备份操作" |
| `request` | 请求 | "请帮我看一下" |
| `greeting` | 问候 | "你好"、"早上好" |
| `farewell` | 告别 | "再见"、"拜拜" |
| `unknown` | 未知 | 无法明确分类的文本 |

## 🔧 技术特性

### 已实现功能
- ✅ 微服务架构设计
- ✅ RESTful API接口
- ✅ 多种意图类型识别
- ✅ 置信度评估
- ✅ 处理时间统计
- ✅ 错误处理和日志记录
- ✅ CORS跨域支持
- ✅ 健康检查接口

### LLM集成能力
- 🤖 OpenAI GPT系列支持
- 🤖 Claude模型支持
- 🤖 可扩展的LLM提供商架构
- 🤖 Mock模式用于测试

## 🧪 测试验证

### 功能测试
```bash
# 运行简化版测试
python test_simple.py
```

### API测试
```bash
# 测试服务状态
curl -X GET http://localhost:8000/

# 测试意图分类
curl -X POST http://localhost:8000/classify \
  -H 'Content-Type: application/json' \
  -d '{"query": "今天天气怎么样？"}'

# 查看支持的意图
curl -X GET http://localhost:8000/intents
```

## 📊 测试结果

所有测试用例均已通过：

- ✅ 问候意图识别 ("你好" → greeting)
- ✅ 告别意图识别 ("再见" → farewell)  
- ✅ 问题意图识别 ("今天天气怎么样？" → question)
- ✅ 命令意图识别 ("请执行备份" → command)
- ✅ 请求意图识别 ("帮我看一下" → request)
- ✅ 未知意图处理 ("abcdefg" → unknown)

## 🔄 下一步计划

这个Query分类器是您意图识别系统的第一个模块。接下来我们可以：

1. **扩展LLM集成** - 配置真实的OpenAI或Claude API
2. **添加更多意图类型** - 根据您的具体需求定制
3. **实体提取功能** - 识别查询中的关键实体
4. **上下文理解** - 支持多轮对话的上下文
5. **其他微服务模块** - 构建完整的意图识别系统

请告诉我您的下一步具体要求，我会继续配合您完成开发！