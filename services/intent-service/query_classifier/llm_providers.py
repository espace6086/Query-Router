from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import json
import time
from loguru import logger

from .models import IntentResult, IntentType
from .intent_config import intent_config


class LLMProvider(ABC):
    """LLM提供商抽象基类"""
    
    @abstractmethod
    async def classify_intent(self, query: str, context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """
        使用LLM对查询进行意图分类
        
        Args:
            query: 用户查询文本
            context: 上下文信息
            
        Returns:
            IntentResult: 意图识别结果
        """
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT提供商"""
    
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo"):
        self.api_key = api_key
        self.model = model
        self.client = None
        
    async def _get_client(self):
        """获取OpenAI客户端"""
        if self.client is None:
            try:
                import openai
                self.client = openai.AsyncOpenAI(api_key=self.api_key)
            except ImportError:
                raise ImportError("请安装openai库: pip install openai")
        return self.client
    
    async def classify_intent(self, query: str, context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """使用OpenAI GPT进行意图分类"""
        start_time = time.time()
        
        try:
            client = await self._get_client()
            
            # 构建意图分类的提示词
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(query, context)
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            result_text = response.choices[0].message.content.strip()
            result = self._parse_response(result_text)
            
            processing_time = time.time() - start_time
            logger.info(f"OpenAI意图分类完成，耗时: {processing_time:.2f}秒")
            
            return result
            
        except Exception as e:
            logger.error(f"OpenAI意图分类失败: {str(e)}")
            return IntentResult(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                explanation=f"分类失败: {str(e)}"
            )
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        return intent_config.build_system_prompt()
    
    def _build_user_prompt(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """构建用户提示词"""
        prompt = f"请分类以下文本的意图：\n\n文本：{query}"
        
        if context:
            prompt += f"\n\n上下文信息：{json.dumps(context, ensure_ascii=False)}"
        
        return prompt
    
    def _parse_response(self, response_text: str) -> IntentResult:
        """解析LLM响应"""
        try:
            # 尝试解析JSON响应
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            
            result_dict = json.loads(response_text)
            
            intent = IntentType(result_dict.get("intent", "unknown"))
            confidence = float(result_dict.get("confidence", 0.0))
            explanation = result_dict.get("explanation")
            entities = result_dict.get("entities", [])
            
            return IntentResult(
                intent=intent,
                confidence=confidence,
                explanation=explanation,
                entities=entities
            )
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning(f"解析LLM响应失败: {str(e)}, 原始响应: {response_text}")
            return IntentResult(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                explanation="响应解析失败"
            )


class MockLLMProvider(LLMProvider):
    """模拟LLM提供商，用于测试"""
    
    async def classify_intent(self, query: str, context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """模拟意图分类"""
        query_lower = query.lower()
        
        # 简单的规则匹配
        if any(word in query_lower for word in ["你好", "hello", "hi", "嗨"]):
            return IntentResult(
                intent=IntentType.GREETING,
                confidence=0.9,
                explanation="检测到问候语"
            )
        elif any(word in query_lower for word in ["再见", "bye", "拜拜"]):
            return IntentResult(
                intent=IntentType.FAREWELL,
                confidence=0.9,
                explanation="检测到告别语"
            )
        elif any(word in query_lower for word in ["？", "?", "什么", "怎么", "如何"]):
            return IntentResult(
                intent=IntentType.QUESTION,
                confidence=0.8,
                explanation="检测到疑问句"
            )
        elif any(word in query_lower for word in ["请", "帮", "能否", "可以"]):
            return IntentResult(
                intent=IntentType.REQUEST,
                confidence=0.7,
                explanation="检测到请求"
            )
        elif any(word in query_lower for word in ["执行", "运行", "启动", "停止"]):
            return IntentResult(
                intent=IntentType.COMMAND,
                confidence=0.8,
                explanation="检测到命令"
            )
        else:
            return IntentResult(
                intent=IntentType.UNKNOWN,
                confidence=0.5,
                explanation="无法明确分类"
            )