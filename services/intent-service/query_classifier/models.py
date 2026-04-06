from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


class IntentType(str, Enum):
    """意图类型枚举"""
    QUESTION = "question"  # 问题
    COMMAND = "command"    # 命令
    REQUEST = "request"    # 请求
    GREETING = "greeting"  # 问候
    FAREWELL = "farewell"  # 告别
    UNKNOWN = "unknown"    # 未知意图


class QueryRequest(BaseModel):
    """查询请求模型"""
    query: str = Field(..., description="用户输入的查询文本", min_length=1, max_length=1000)
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文信息")
    user_id: Optional[str] = Field(default=None, description="用户ID")


class IntentResult(BaseModel):
    """意图识别结果"""
    intent: IntentType = Field(..., description="识别出的意图类型")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度")
    explanation: Optional[str] = Field(default=None, description="解释说明")
    entities: Optional[List[Dict[str, Any]]] = Field(default=None, description="提取的实体")


class QueryResponse(BaseModel):
    """查询响应模型"""
    success: bool = Field(..., description="处理是否成功")
    result: Optional[IntentResult] = Field(default=None, description="意图识别结果")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    processing_time: float = Field(..., description="处理时间（秒）")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    version: str = Field(..., description="服务版本")
    timestamp: str = Field(..., description="时间戳")