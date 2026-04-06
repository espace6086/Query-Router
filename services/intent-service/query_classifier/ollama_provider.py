import json
import time
import httpx
from typing import Dict, Any, Optional
from loguru import logger

from .models import IntentResult, IntentType
from .intent_config import intent_config


class OllamaProvider:
    """Ollama本地LLM提供商"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen3:8b"):
        self.base_url = base_url
        self.model = model
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def _check_connection(self) -> bool:
        """检查Ollama服务连接"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama连接检查失败: {str(e)}")
            return False
    
    async def classify_intent(self, query: str, context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """使用Ollama进行意图分类"""
        start_time = time.time()
        
        try:
            # 检查连接
            if not await self._check_connection():
                raise Exception("无法连接到Ollama服务")
            
            # 构建提示词
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(query, context)
            
            # 调用Ollama API
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "top_p": 0.9,
                        "max_tokens": 200
                    }
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Ollama API错误: {response.status_code}")
            
            result_text = response.json().get("response", "").strip()
            result = self._parse_response(result_text)
            
            processing_time = time.time() - start_time
            logger.info(f"Ollama意图分类完成，耗时: {processing_time:.2f}秒")
            
            return result
            
        except Exception as e:
            logger.error(f"Ollama意图分类失败: {str(e)}")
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
            # 清理响应文本
            response_text = response_text.strip()
            
            # 移除可能的markdown标记
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            
            # 查找JSON部分
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_text = response_text[start_idx:end_idx]
                result_dict = json.loads(json_text)
                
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
            else:
                raise ValueError("未找到有效的JSON格式")
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning(f"解析Ollama响应失败: {str(e)}, 原始响应: {response_text}")
            return IntentResult(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                explanation="响应解析失败"
            )
    
    async def close(self):
        """关闭客户端连接"""
        await self.client.aclose()