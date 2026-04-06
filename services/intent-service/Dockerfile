FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt .

# 安装依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制服务代码
COPY . .

# 创建非root用户
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# 暴露端口
EXPOSE 8002

# 设置环境变量
ENV INTENT_HOST=0.0.0.0
ENV INTENT_PORT=8002
ENV OLLAMA_BASE_URL=localhost:11434
ENV OLLAMA_MODEL=qwen3:8b
ENV INTENT_CONFIG_PATH=intent_config.json

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8002/health || exit 1

# 启动命令
CMD ["python", "main.py"]