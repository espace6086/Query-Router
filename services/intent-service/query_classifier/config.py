try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # OpenAI配置
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-3.5-turbo"
    
    # 服务配置
    service_host: str = "0.0.0.0"
    service_port: int = 8000
    
    # 日志配置
    log_level: str = "INFO"
    
    # Ollama配置
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"
    
    # 其他LLM配置
    anthropic_api_key: Optional[str] = None
    claude_model: str = "claude-3-sonnet-20240229"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()