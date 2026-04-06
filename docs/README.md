# Query分类器微服务

基于LLM大语言模型的Query意图识别微服务

## 功能特性
- 支持多种LLM模型（OpenAI GPT、Claude等）
- 意图分类和置信度评估
- RESTful API接口
- 异步处理
- 完整的日志记录

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env

# 启动服务
uvicorn query_classifier.main:app --reload --host 0.0.0.0 --port 8000
```

## API文档
启动服务后访问 http://localhost:8000/docs