FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 安装curl（用于健康检查）
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# 复制服务代码
COPY . .

# 创建非root用户
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# 暴露端口
EXPOSE 8004

# 设置环境变量
ENV SQL_HOST=0.0.0.0
ENV SQL_PORT=8004
ENV OLLAMA_BASE_URL=localhost:11434
ENV OLLAMA_MODEL=qwen3:8b
ENV SQL_CONFIG_PATH=sql_config.json
ENV OLLAMA_TIMEOUT=30
ENV OLLAMA_MAX_TOKENS=500
ENV OLLAMA_TEMPERATURE=0.1
ENV OLLAMA_TOP_P=0.9

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8004/health || exit 1

# 启动命令
CMD ["python", "main.py"]