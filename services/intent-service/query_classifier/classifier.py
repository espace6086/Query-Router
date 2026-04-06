import time
from typing import Optional
from loguru import logger
from .models import QueryRequest, QueryResponse, IntentResult
from .llm_providers import LLMProvider, OpenAIProvider, MockLLMProvider
from .ollama_provider import OllamaProvider


class QueryClassifier:
    """Query分类器核心类"""
    
    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider
        
    async def classify(self, request: QueryRequest) -> QueryResponse:
        """
        对查询进行意图分类
        
        Args:
            request: 查询请求
            
        Returns:
            QueryResponse: 分类结果
        """
        start_time = time.time()
        
        try:
            logger.info(f"开始处理查询: {request.query[:50]}...")
            
            # 调用LLM进行意图分类
            result = await self.llm_provider.classify_intent(
                query=request.query,
                context=request.context
            )
            
            processing_time = time.time() - start_time
            
            logger.info(f"查询分类完成: {result.intent}, 置信度: {result.confidence:.2f}")
            
            return QueryResponse(
                success=True,
                result=result,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_message = f"分类处理失败: {str(e)}"
            
            logger.error(error_message)
            
            return QueryResponse(
                success=False,
                error_message=error_message,
                processing_time=processing_time
            )
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            # 使用简单的测试查询检查LLM连接
            test_request = QueryRequest(query="你好")
            result = await self.classify(test_request)
            return result.success
        except Exception as e:
            logger.error(f"健康检查失败: {str(e)}")
            return False


def create_classifier(provider_type: str = "mock", **kwargs) -> QueryClassifier:
    """
    创建分类器实例
    
    Args:
        provider_type: LLM提供商类型 ("openai", "ollama", "mock")
        **kwargs: 提供商初始化参数
        
    Returns:
        QueryClassifier: 分类器实例
    """
    if provider_type.lower() == "openai":
        api_key = kwargs.get("api_key")
        if not api_key:
            raise ValueError("OpenAI提供商需要api_key参数")
        model = kwargs.get("model", "gpt-3.5-turbo")
        provider = OpenAIProvider(api_key=api_key, model=model)
    elif provider_type.lower() == "ollama":
        base_url = kwargs.get("base_url", "http://localhost:11434")
        model = kwargs.get("model", "qwen3:8b")
        provider = OllamaProvider(base_url=base_url, model=model)
    else:
        provider = MockLLMProvider()
    
    return QueryClassifier(provider)