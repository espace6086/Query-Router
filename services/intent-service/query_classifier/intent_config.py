import json
import os
from typing import Dict, List, Any, Optional
from loguru import logger


class IntentConfig:
    """意图配置管理器"""
    
    def __init__(self, config_path: str = None):
        self.config_path = config_path or os.path.join(os.path.dirname(__file__), "..", "intent_config.json")
        self._config = None
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
            logger.info(f"意图配置加载成功: {self.config_path}")
        except FileNotFoundError:
            logger.error(f"意图配置文件未找到: {self.config_path}")
            self._load_default_config()
        except json.JSONDecodeError as e:
            logger.error(f"意图配置文件格式错误: {str(e)}")
            self._load_default_config()
    
    def _load_default_config(self):
        """加载默认配置"""
        self._config = {
            "intents": {
                "question": {
                    "name": "question",
                    "description": "问题（用户在询问信息、寻求答案）",
                    "examples": ["今天天气怎么样？"],
                    "keywords": ["？", "?", "什么", "怎么", "如何"]
                },
                "command": {
                    "name": "command",
                    "description": "命令（用户要求执行特定操作）",
                    "examples": ["打开音乐播放器"],
                    "keywords": ["执行", "运行", "启动", "停止"]
                },
                "request": {
                    "name": "request",
                    "description": "请求（用户请求某种服务或帮助）",
                    "examples": ["请帮我看一下"],
                    "keywords": ["请", "帮", "能否", "可以"]
                },
                "greeting": {
                    "name": "greeting",
                    "description": "问候（打招呼、寒暄）",
                    "examples": ["你好"],
                    "keywords": ["你好", "hello", "hi"]
                },
                "farewell": {
                    "name": "farewell",
                    "description": "告别（再见、结束对话）",
                    "examples": ["再见"],
                    "keywords": ["再见", "bye", "拜拜"]
                },
                "unknown": {
                    "name": "unknown",
                    "description": "未知意图（无法明确分类）",
                    "examples": ["无法理解的文本"],
                    "keywords": []
                }
            },
            "default_intent": "unknown",
            "version": "1.0"
        }
        logger.warning("使用默认意图配置")
    
    def get_intents(self) -> Dict[str, Any]:
        """获取所有意图配置"""
        return self._config.get("intents", {})
    
    def get_intent_names(self) -> List[str]:
        """获取所有意图名称"""
        return list(self.get_intents().keys())
    
    def get_intent_info(self, intent_name: str) -> Optional[Dict[str, Any]]:
        """获取特定意图信息"""
        return self.get_intents().get(intent_name)
    
    def get_intent_description(self, intent_name: str) -> str:
        """获取意图描述"""
        intent_info = self.get_intent_info(intent_name)
        return intent_info.get("description", "") if intent_info else ""
    
    def get_intent_examples(self, intent_name: str) -> List[str]:
        """获取意图示例"""
        intent_info = self.get_intent_info(intent_name)
        return intent_info.get("examples", []) if intent_info else []
    
    def get_intent_keywords(self, intent_name: str) -> List[str]:
        """获取意图关键词"""
        intent_info = self.get_intent_info(intent_name)
        return intent_info.get("keywords", []) if intent_info else []
    
    def get_default_intent(self) -> str:
        """获取默认意图"""
        return self._config.get("default_intent", "unknown")
    
    def build_system_prompt(self) -> str:
        """构建系统提示词"""
        intents = self.get_intents()
        
        prompt_parts = [
            "你是一个专业的意图分类助手。请分析用户输入的文本，识别其意图类型。",
            "",
            "支持的意图类型："
        ]
        
        for i, (intent_name, intent_info) in enumerate(intents.items(), 1):
            description = intent_info.get("description", "")
            examples = intent_info.get("examples", [])
            
            prompt_parts.append(f"{i}. {intent_name} - {description}")
            
            if examples:
                example_text = "、".join(examples[:3])  # 最多显示3个示例
                prompt_parts.append(f"   示例：{example_text}")
        
        prompt_parts.extend([
            "",
            "请严格按照JSON格式返回结果，包含以下字段：",
            "{",
            '  "intent": "意图类型",',
            '  "confidence": 置信度(0-1之间的浮点数),',
            '  "explanation": "分类理由",',
            '  "entities": []',
            "}",
            "",
            "请只返回JSON，不要包含其他文字。"
        ])
        
        return "\n".join(prompt_parts)
    
    def add_intent(self, intent_name: str, description: str, examples: List[str] = None, keywords: List[str] = None):
        """添加新意图"""
        if intent_name not in self._config["intents"]:
            self._config["intents"][intent_name] = {
                "name": intent_name,
                "description": description,
                "examples": examples or [],
                "keywords": keywords or []
            }
            logger.info(f"添加新意图: {intent_name}")
        else:
            logger.warning(f"意图已存在: {intent_name}")
    
    def update_intent(self, intent_name: str, **kwargs):
        """更新意图配置"""
        if intent_name in self._config["intents"]:
            self._config["intents"][intent_name].update(kwargs)
            logger.info(f"更新意图配置: {intent_name}")
        else:
            logger.warning(f"意图不存在: {intent_name}")
    
    def remove_intent(self, intent_name: str):
        """删除意图"""
        if intent_name in self._config["intents"]:
            del self._config["intents"][intent_name]
            logger.info(f"删除意图: {intent_name}")
        else:
            logger.warning(f"意图不存在: {intent_name}")
    
    def save_config(self):
        """保存配置到文件"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, ensure_ascii=False, indent=2)
            logger.info(f"意图配置已保存: {self.config_path}")
        except Exception as e:
            logger.error(f"保存意图配置失败: {str(e)}")
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        logger.info("意图配置已重新加载")
    
    def get_api_response_format(self) -> Dict[str, Any]:
        """获取API响应格式的意图列表"""
        intents = self.get_intents()
        return [
            {
                "type": intent_name,
                "description": intent_info.get("description", ""),
                "examples": intent_info.get("examples", [])
            }
            for intent_name, intent_info in intents.items()
        ]


# 全局配置实例
intent_config = IntentConfig()