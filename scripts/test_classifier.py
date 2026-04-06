import pytest
import asyncio
from query_classifier.classifier import create_classifier
from query_classifier.models import QueryRequest, IntentType


class TestQueryClassifier:
    """Query分类器测试类"""
    
    @pytest.fixture
    def mock_classifier(self):
        """创建模拟分类器"""
        return create_classifier(provider_type="mock")
    
    @pytest.mark.asyncio
    async def test_greeting_classification(self, mock_classifier):
        """测试问候意图分类"""
        request = QueryRequest(query="你好")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.result.intent == IntentType.GREETING
        assert response.result.confidence > 0.8
    
    @pytest.mark.asyncio
    async def test_question_classification(self, mock_classifier):
        """测试问题意图分类"""
        request = QueryRequest(query="今天天气怎么样？")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.result.intent == IntentType.QUESTION
        assert response.result.confidence > 0.7
    
    @pytest.mark.asyncio
    async def test_command_classification(self, mock_classifier):
        """测试命令意图分类"""
        request = QueryRequest(query="请执行备份操作")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.result.intent == IntentType.COMMAND
        assert response.result.confidence > 0.7
    
    @pytest.mark.asyncio
    async def test_farewell_classification(self, mock_classifier):
        """测试告别意图分类"""
        request = QueryRequest(query="再见")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.result.intent == IntentType.FAREWELL
        assert response.result.confidence > 0.8
    
    @pytest.mark.asyncio
    async def test_unknown_classification(self, mock_classifier):
        """测试未知意图分类"""
        request = QueryRequest(query="abcdefg")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.result.intent == IntentType.UNKNOWN
    
    @pytest.mark.asyncio
    async def test_health_check(self, mock_classifier):
        """测试健康检查"""
        is_healthy = await mock_classifier.health_check()
        assert is_healthy is True
    
    @pytest.mark.asyncio
    async def test_processing_time(self, mock_classifier):
        """测试处理时间记录"""
        request = QueryRequest(query="你好")
        response = await mock_classifier.classify(request)
        
        assert response.success is True
        assert response.processing_time > 0
        assert response.processing_time < 10  # 应该在10秒内完成