"""
【2】实体提取层
从查询中提取表、字段、值等实体
"""

import re
import json
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path


class EntityExtractor:
    """实体提取器"""
    
    def __init__(self, schema_path: Optional[str] = None):
        """
        初始化实体提取器
        
        Args:
            schema_path: 数据库 schema 文件路径
        """
        if schema_path is None:
            schema_path = Path(__file__).parent.parent / "config" / "db_schema.json"
        
        with open(schema_path, "r", encoding="utf-8") as f:
            self.schema = json.load(f)
        
        self.tables = self.schema.get("tables", {})
        self.relations = self.schema.get("relations", [])
        
        # 构建实体映射
        self._build_entity_mappings()
    
    def _build_entity_mappings(self):
        """构建实体名称到数据库对象的映射"""
        self.table_mappings = {}  # 中文表名 -> 表名
        self.field_mappings = {}  # 中文字段名 -> (表名, 字段名)
        self.value_patterns = {}  # 字段类型 -> 值提取模式
        
        for table_name, table_info in self.tables.items():
            # 表名映射
            name_cn = table_info.get("name_cn", "")
            if name_cn:
                self.table_mappings[name_cn] = table_name
                # 添加常见别名
                aliases = self._get_table_aliases(name_cn)
                for alias in aliases:
                    self.table_mappings[alias] = table_name
            
            # 字段映射
            fields = table_info.get("fields", {})
            for field_name, field_info in fields.items():
                field_name_cn = field_info.get("name_cn", "")
                if field_name_cn:
                    key = f"{table_name}.{field_name_cn}"
                    self.field_mappings[field_name_cn] = (table_name, field_name)
                    self.field_mappings[key] = (table_name, field_name)
                    
                    # 添加字段别名
                    field_aliases = self._get_field_aliases(field_name_cn, field_info)
                    for alias in field_aliases:
                        self.field_mappings[alias] = (table_name, field_name)
                        self.field_mappings[f"{table_name}.{alias}"] = (table_name, field_name)
    
    def _get_table_aliases(self, name_cn: str) -> List[str]:
        """获取表的中文别名"""
        alias_map = {
            "员工": ["员工", "职员", "人员", "同事", "大家"],
            "部门": ["部门", "团队", "科室", "单位"],
            "考勤": ["考勤", "打卡", "出勤"],
            "绩效": ["绩效", "考核", "业绩", "表现"],
            "请假": ["请假", "休假", "假期", "休息"]
        }
        return alias_map.get(name_cn, [])
    
    def _get_field_aliases(self, name_cn: str, field_info: Dict) -> List[str]:
        """获取字段的中文别名"""
        alias_map = {
            "姓名": ["姓名", "名字", "叫什么"],
            "性别": ["性别", "男女"],
            "年龄": ["年龄", "岁数", "多大"],
            "薪资": ["薪资", "工资", "薪水", "收入", "月薪", "待遇"],
            "职位": ["职位", "岗位", "职务", "做什么"],
            "部门": ["部门", "在哪个部门", "所属部门"],
            "入职日期": ["入职日期", "入职时间", "什么时候入职", "来了多久"],
            "状态": ["状态", "在职", "离职"]
        }
        return alias_map.get(name_cn, [])
    
    def extract(self, query: str, normalized_intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        从查询中提取实体
        
        Args:
            query: 用户查询
            normalized_intent: 归一化后的意图
            
        Returns:
            提取的实体信息
        """
        entities = {
            "tables": [],
            "fields": [],
            "conditions": [],
            "values": [],
            "relations": [],
            "target_table": None,
            "target_fields": [],
            "aggregation_field": None
        }
        
        # 1. 提取目标表
        entities["target_table"] = self._extract_target_table(query, normalized_intent)
        
        # 2. 提取目标字段
        entities["target_fields"] = self._extract_target_fields(query, entities["target_table"])
        
        # 3. 提取查询条件
        entities["conditions"] = self._extract_conditions(query, entities["target_table"])
        
        # 4. 提取聚合字段
        entities["aggregation_field"] = self._extract_aggregation_field(query, normalized_intent)
        
        # 5. 提取表关系
        entities["relations"] = self._extract_relations(entities["tables"])
        
        return entities
    
    def _extract_target_table(self, query: str, normalized_intent: Dict[str, Any]) -> Optional[str]:
        """提取目标表"""
        # 从意图操作获取默认表
        operation = normalized_intent.get("operation", {})
        default_table = operation.get("table")
        
        if default_table and default_table in self.tables:
            return default_table
        
        # 从查询中匹配表名
        query_lower = query.lower()
        for alias, table_name in self.table_mappings.items():
            if alias in query_lower:
                return table_name
        
        # 默认返回 employees 表
        return "employees"
    
    def _extract_target_fields(self, query: str, table_name: Optional[str]) -> List[Dict[str, Any]]:
        """提取目标字段"""
        fields = []
        query_lower = query.lower()
        
        if not table_name or table_name not in self.tables:
            return fields
        
        table_info = self.tables[table_name]
        table_fields = table_info.get("fields", {})
        
        # 检查每个字段的别名
        for field_name, field_info in table_fields.items():
            field_name_cn = field_info.get("name_cn", "")
            aliases = self._get_field_aliases(field_name_cn, field_info)
            
            for alias in aliases:
                if alias in query_lower:
                    fields.append({
                        "table": table_name,
                        "field": field_name,
                        "name_cn": field_name_cn,
                        "type": field_info.get("type"),
                        "alias_matched": alias
                    })
                    break
        
        # 如果没有匹配到字段，默认返回所有字段或特定字段
        if not fields:
            # 检查是否是计数查询
            if "多少" in query or "数量" in query or "个数" in query:
                fields.append({
                    "table": table_name,
                    "field": "id",
                    "name_cn": "ID",
                    "type": "INTEGER",
                    "is_count": True
                })
            else:
                # 默认返回 name 字段
                if "name" in table_fields:
                    fields.append({
                        "table": table_name,
                        "field": "name",
                        "name_cn": "姓名",
                        "type": "VARCHAR"
                    })
        
        return fields
    
    def _extract_conditions(self, query: str, table_name: Optional[str]) -> List[Dict[str, Any]]:
        """提取查询条件"""
        conditions = []
        query_lower = query.lower()
        
        if not table_name or table_name not in self.tables:
            return conditions
        
        table_info = self.tables[table_name]
        table_fields = table_info.get("fields", {})
        
        # 条件操作符模式
        operator_patterns = [
            (r"(.+?)\s*(大于|超过|高于|多于)\s*(.+?)", ">", self._extract_number),
            (r"(.+?)\s*(小于|低于|少于|不足)\s*(.+?)", "<", self._extract_number),
            (r"(.+?)\s*(等于|是|为)\s*(.+?)", "=", self._extract_value),
            (r"(.+?)\s*(不等于|不是|非)\s*(.+?)", "!=", self._extract_value),
            (r"(.+?)\s*在\s*(.+?)\s*和\s*(.+?)\s*之间", "BETWEEN", self._extract_range),
            (r"(.+?)\s*包含\s*(.+?)", "LIKE", self._extract_value),
        ]
        
        for pattern, operator, extractor in operator_patterns:
            matches = re.finditer(pattern, query_lower)
            for match in matches:
                field_hint = match.group(1).strip()
                value_raw = match.group(2).strip() if operator != "BETWEEN" else (match.group(2).strip(), match.group(3).strip())
                
                # 根据字段提示找到实际字段
                field_info = self._match_field_by_hint(field_hint, table_fields)
                if field_info:
                    value = extractor(value_raw, field_info.get("type"))
                    if value is not None:
                        conditions.append({
                            "table": table_name,
                            "field": field_info["field"],
                            "field_cn": field_info["name_cn"],
                            "operator": operator,
                            "value": value,
                            "type": field_info.get("type")
                        })
        
        # 提取枚举值条件
        for field_name, field_info in table_fields.items():
            enum_values = field_info.get("enum", [])
            if enum_values:
                for enum_val in enum_values:
                    if enum_val in query_lower:
                        conditions.append({
                            "table": table_name,
                            "field": field_name,
                            "field_cn": field_info.get("name_cn"),
                            "operator": "=",
                            "value": enum_val,
                            "type": field_info.get("type")
                        })
                        break
        
        return conditions
    
    def _match_field_by_hint(self, hint: str, table_fields: Dict) -> Optional[Dict]:
        """根据提示匹配字段"""
        hint = hint.lower()
        
        for field_name, field_info in table_fields.items():
            name_cn = field_info.get("name_cn", "").lower()
            aliases = self._get_field_aliases(field_info.get("name_cn", ""), field_info)
            
            # 直接匹配
            if hint in name_cn or name_cn in hint:
                return {**field_info, "field": field_name}
            
            # 别名匹配
            for alias in aliases:
                if hint in alias.lower() or alias.lower() in hint:
                    return {**field_info, "field": field_name}
        
        return None
    
    def _extract_aggregation_field(self, query: str, normalized_intent: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """提取聚合字段"""
        aggregation = normalized_intent.get("aggregation")
        if not aggregation:
            return None
        
        # 查找聚合的目标字段
        query_lower = query.lower()
        
        # 常见的聚合字段
        agg_field_patterns = {
            "salary": ["工资", "薪资", "薪水", "收入"],
            "age": ["年龄", "岁数"],
            "score": ["分数", "绩效", "成绩"]
        }
        
        for field, patterns in agg_field_patterns.items():
            for pattern in patterns:
                if pattern in query_lower:
                    return {
                        "field": field,
                        "aggregation": aggregation,
                        "name_cn": pattern
                    }
        
        # 默认返回 id 字段用于计数
        if aggregation == "COUNT":
            return {
                "field": "id",
                "aggregation": "COUNT",
                "name_cn": "数量"
            }
        
        return None
    
    def _extract_relations(self, tables: List[str]) -> List[Dict[str, Any]]:
        """提取表关系"""
        relations = []
        
        for relation in self.relations:
            from_table = relation.get("from", "").split(".")[0]
            to_table = relation.get("to", "").split(".")[0]
            
            if from_table in tables and to_table in tables:
                relations.append(relation)
        
        return relations
    
    def _extract_number(self, value_str: str, field_type: str) -> Optional[float]:
        """提取数字值"""
        try:
            # 提取数字
            numbers = re.findall(r'\d+\.?\d*', value_str)
            if numbers:
                return float(numbers[0])
        except:
            pass
        return None
    
    def _extract_value(self, value_str: str, field_type: str) -> Any:
        """提取值"""
        value_str = value_str.strip()
        
        # 尝试转换为数字
        try:
            if "." in value_str:
                return float(value_str)
            else:
                return int(value_str)
        except:
            pass
        
        # 返回字符串
        return value_str
    
    def _extract_range(self, value_tuple: Tuple[str, str], field_type: str) -> Optional[List]:
        """提取范围值"""
        try:
            start = self._extract_number(value_tuple[0], field_type)
            end = self._extract_number(value_tuple[1], field_type)
            if start is not None and end is not None:
                return [start, end]
        except:
            pass
        return None
