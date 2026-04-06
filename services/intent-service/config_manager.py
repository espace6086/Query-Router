#!/usr/bin/env python3
"""
意图配置管理工具
"""

import json
import argparse
import sys
from typing import List, Dict, Any


class IntentConfigManager:
    """意图配置管理器"""
    
    def __init__(self, config_path="intent_config.json"):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"❌ 配置文件不存在: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"❌ 配置文件格式错误: {str(e)}")
            sys.exit(1)
    
    def _save_config(self):
        """保存配置"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            print(f"✅ 配置已保存到: {self.config_path}")
        except Exception as e:
            print(f"❌ 保存配置失败: {str(e)}")
            sys.exit(1)
    
    def list_intents(self):
        """列出所有意图"""
        intents = self.config.get("intents", {})
        print(f"📋 意图列表 (共{len(intents)}个):")
        print("=" * 60)
        
        for i, (intent_name, intent_info) in enumerate(intents.items(), 1):
            description = intent_info.get("description", "")
            examples = intent_info.get("examples", [])
            keywords = intent_info.get("keywords", [])
            
            print(f"\n{i}. {intent_name}")
            print(f"   描述: {description}")
            if examples:
                print(f"   示例: {', '.join(examples[:3])}")
            if keywords:
                print(f"   关键词: {', '.join(keywords[:5])}")
    
    def show_intent(self, intent_name: str):
        """显示特定意图详情"""
        intents = self.config.get("intents", {})
        if intent_name not in intents:
            print(f"❌ 意图不存在: {intent_name}")
            return
        
        intent_info = intents[intent_name]
        print(f"📝 意图详情: {intent_name}")
        print("=" * 40)
        print(f"描述: {intent_info.get('description', '')}")
        print(f"示例: {json.dumps(intent_info.get('examples', []), ensure_ascii=False, indent=2)}")
        print(f"关键词: {json.dumps(intent_info.get('keywords', []), ensure_ascii=False, indent=2)}")
    
    def add_intent(self, intent_name: str, description: str, examples: List[str] = None, keywords: List[str] = None):
        """添加新意图"""
        intents = self.config.get("intents", {})
        
        if intent_name in intents:
            print(f"❌ 意图已存在: {intent_name}")
            return
        
        intents[intent_name] = {
            "name": intent_name,
            "description": description,
            "examples": examples or [],
            "keywords": keywords or []
        }
        
        self._save_config()
        print(f"✅ 意图 '{intent_name}' 添加成功")
    
    def update_intent(self, intent_name: str, description: str = None, examples: List[str] = None, keywords: List[str] = None):
        """更新意图"""
        intents = self.config.get("intents", {})
        
        if intent_name not in intents:
            print(f"❌ 意图不存在: {intent_name}")
            return
        
        intent_info = intents[intent_name]
        
        if description is not None:
            intent_info["description"] = description
        if examples is not None:
            intent_info["examples"] = examples
        if keywords is not None:
            intent_info["keywords"] = keywords
        
        self._save_config()
        print(f"✅ 意图 '{intent_name}' 更新成功")
    
    def remove_intent(self, intent_name: str):
        """删除意图"""
        intents = self.config.get("intents", {})
        default_intent = self.config.get("default_intent", "unknown")
        
        if intent_name not in intents:
            print(f"❌ 意图不存在: {intent_name}")
            return
        
        if intent_name == default_intent:
            print(f"❌ 不能删除默认意图: {intent_name}")
            return
        
        del intents[intent_name]
        self._save_config()
        print(f"✅ 意图 '{intent_name}' 删除成功")
    
    def set_default_intent(self, intent_name: str):
        """设置默认意图"""
        intents = self.config.get("intents", {})
        
        if intent_name not in intents:
            print(f"❌ 意图不存在: {intent_name}")
            return
        
        self.config["default_intent"] = intent_name
        self._save_config()
        print(f"✅ 默认意图设置为: {intent_name}")
    
    def validate_config(self):
        """验证配置"""
        intents = self.config.get("intents", {})
        default_intent = self.config.get("default_intent", "unknown")
        
        print("🔍 配置验证:")
        print("=" * 30)
        
        # 检查默认意图
        if default_intent not in intents:
            print(f"❌ 默认意图 '{default_intent}' 不存在")
        else:
            print(f"✅ 默认意图有效: {default_intent}")
        
        # 检查意图结构
        valid_count = 0
        for intent_name, intent_info in intents.items():
            required_fields = ["name", "description"]
            missing_fields = [field for field in required_fields if field not in intent_info]
            
            if missing_fields:
                print(f"❌ 意图 '{intent_name}' 缺少字段: {missing_fields}")
            else:
                valid_count += 1
        
        print(f"✅ 有效意图: {valid_count}/{len(intents)}")
        
        # 检查重复关键词
        all_keywords = {}
        for intent_name, intent_info in intents.items():
            keywords = intent_info.get("keywords", [])
            for keyword in keywords:
                if keyword in all_keywords:
                    print(f"⚠️ 关键词重复: '{keyword}' (在 {all_keywords[keyword]} 和 {intent_name})")
                else:
                    all_keywords[keyword] = intent_name
        
        print(f"✅ 配置验证完成")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="意图配置管理工具")
    parser.add_argument("--config", default="intent_config.json", help="配置文件路径")
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # 列出所有意图
    subparsers.add_parser("list", help="列出所有意图")
    
    # 显示意图详情
    show_parser = subparsers.add_parser("show", help="显示意图详情")
    show_parser.add_argument("name", help="意图名称")
    
    # 添加意图
    add_parser = subparsers.add_parser("add", help="添加新意图")
    add_parser.add_argument("name", help="意图名称")
    add_parser.add_argument("description", help="意图描述")
    add_parser.add_argument("--examples", nargs="*", default=[], help="示例列表")
    add_parser.add_argument("--keywords", nargs="*", default=[], help="关键词列表")
    
    # 更新意图
    update_parser = subparsers.add_parser("update", help="更新意图")
    update_parser.add_argument("name", help="意图名称")
    update_parser.add_argument("--description", help="意图描述")
    update_parser.add_argument("--examples", nargs="*", help="示例列表")
    update_parser.add_argument("--keywords", nargs="*", help="关键词列表")
    
    # 删除意图
    remove_parser = subparsers.add_parser("remove", help="删除意图")
    remove_parser.add_argument("name", help="意图名称")
    
    # 设置默认意图
    set_default_parser = subparsers.add_parser("set-default", help="设置默认意图")
    set_default_parser.add_argument("name", help="意图名称")
    
    # 验证配置
    subparsers.add_parser("validate", help="验证配置")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = IntentConfigManager(args.config)
    
    if args.command == "list":
        manager.list_intents()
    elif args.command == "show":
        manager.show_intent(args.name)
    elif args.command == "add":
        manager.add_intent(args.name, args.description, args.examples, args.keywords)
    elif args.command == "update":
        manager.update_intent(args.name, args.description, args.examples, args.keywords)
    elif args.command == "remove":
        manager.remove_intent(args.name)
    elif args.command == "set-default":
        manager.set_default_intent(args.name)
    elif args.command == "validate":
        manager.validate_config()


if __name__ == "__main__":
    main()