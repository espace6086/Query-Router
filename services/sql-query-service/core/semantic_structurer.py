"""
【3】语义结构化层
生成标准语义骨架（Semantic Skeleton）
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta


class SemanticStructurer:
    """语义结构化器"""
    
    def __init__(self):
        self.sql_templates = {
            "SELECT": "SELECT {fields} FROM {table} {joins} {where} {group_by} {order_by} {limit}",
            "COUNT": "SELECT COUNT({field}) as count FROM {table} {joins} {where}",
            "SUM": "SELECT SUM({field}) as total FROM {table} {joins} {where}",
            "AVG": "SELECT AVG({field}) as average FROM {table} {joins} {where}",
            "MAX": "SELECT MAX({field}) as max_value FROM {table} {joins} {where}",
            "MIN": "SELECT MIN({field}) as min_value FROM {table} {joins} {where}",
            "GROUP_BY": "SELECT {group_fields}, {aggregation} FROM {table} {joins} {where} {group_by}"
        }
    
    def structure(self, normalized_intent: Dict[str, Any], 
                  entities: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成语义结构
        
        Args:
            normalized_intent: 归一化后的意图
            entities: 提取的实体
            
        Returns:
            标准语义结构
        """
        semantic_skeleton = {
            "version": "1.0",
            "generated_at": datetime.now().isoformat(),
            "query_type": normalized_intent.get("query_type", "SELECT"),
            "operation": normalized_intent.get("operation", {}),
            "structure": {
                "select": self._build_select_clause(normalized_intent, entities),
                "from": self._build_from_clause(entities),
                "join": self._build_join_clause(entities),
                "where": self._build_where_clause(entities),
                "group_by": self._build_group_by_clause(normalized_intent, entities),
                "order_by": self._build_order_by_clause(normalized_intent, entities),
                "limit": self._build_limit_clause(normalized_intent)
            },
            "metadata": {
                "confidence": normalized_intent.get("confidence", 0),
                "time_context": normalized_intent.get("time_context"),
                "aggregation": normalized_intent.get("aggregation"),
                "target_table": entities.get("target_table"),
                "target_fields": entities.get("target_fields", []),
                "conditions": entities.get("conditions", [])
            }
        }
        
        # 生成 SQL 预览
        semantic_skeleton["sql_preview"] = self._generate_sql_preview(semantic_skeleton)
        
        return semantic_skeleton
    
    def _build_select_clause(self, normalized_intent: Dict[str, Any], 
                            entities: Dict[str, Any]) -> Dict[str, Any]:
        """构建 SELECT 子句"""
        query_type = normalized_intent.get("query_type", "SELECT")
        target_fields = entities.get("target_fields", [])
        aggregation_field = entities.get("aggregation_field")
        
        select_clause = {
            "type": query_type,
            "fields": [],
            "distinct": False
        }
        
        if query_type in ["COUNT", "SUM", "AVG", "MAX", "MIN"]:
            # 聚合查询
            if aggregation_field:
                select_clause["fields"].append({
                    "aggregation": query_type,
                    "field": aggregation_field.get("field", "id"),
                    "alias": self._get_aggregation_alias(query_type)
                })
            else:
                select_clause["fields"].append({
                    "aggregation": query_type,
                    "field": "id",
                    "alias": self._get_aggregation_alias(query_type)
                })
        else:
            # 普通查询
            if target_fields:
                for field in target_fields:
                    select_clause["fields"].append({
                        "table": field.get("table"),
                        "field": field.get("field"),
                        "alias": None
                    })
            else:
                # 默认查询所有字段
                select_clause["fields"].append({
                    "table": entities.get("target_table"),
                    "field": "*",
                    "alias": None
                })
        
        return select_clause
    
    def _build_from_clause(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """构建 FROM 子句"""
        target_table = entities.get("target_table")
        
        return {
            "table": target_table,
            "alias": self._get_table_alias(target_table)
        }
    
    def _build_join_clause(self, entities: Dict[str, Any]) -> List[Dict[str, Any]]:
        """构建 JOIN 子句"""
        joins = []
        relations = entities.get("relations", [])
        
        for relation in relations:
            from_parts = relation.get("from", "").split(".")
            to_parts = relation.get("to", "").split(".")
            
            if len(from_parts) == 2 and len(to_parts) == 2:
                joins.append({
                    "type": "INNER JOIN",
                    "table": to_parts[0],
                    "alias": self._get_table_alias(to_parts[0]),
                    "on": {
                        "left_table": from_parts[0],
                        "left_field": from_parts[1],
                        "right_table": to_parts[0],
                        "right_field": to_parts[1]
                    }
                })
        
        return joins
    
    def _build_where_clause(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """构建 WHERE 子句"""
        conditions = entities.get("conditions", [])
        
        where_clause = {
            "conditions": [],
            "logic": "AND"
        }
        
        for condition in conditions:
            where_clause["conditions"].append({
                "table": condition.get("table"),
                "field": condition.get("field"),
                "operator": condition.get("operator"),
                "value": condition.get("value"),
                "type": condition.get("type")
            })
        
        return where_clause
    
    def _build_group_by_clause(self, normalized_intent: Dict[str, Any], 
                               entities: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """构建 GROUP BY 子句"""
        group_by = normalized_intent.get("group_by")
        
        if not group_by:
            return None
        
        return {
            "fields": [
                {
                    "table": entities.get("target_table"),
                    "field": field
                }
                for field in group_by
            ]
        }
    
    def _build_order_by_clause(self, normalized_intent: Dict[str, Any], 
                               entities: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """构建 ORDER BY 子句"""
        # 根据查询类型决定排序
        query_type = normalized_intent.get("query_type")
        
        if query_type in ["MAX", "MIN"]:
            # 极值查询默认按目标字段排序
            target_fields = entities.get("target_fields", [])
            if target_fields:
                return {
                    "fields": [{
                        "table": target_fields[0].get("table"),
                        "field": target_fields[0].get("field"),
                        "direction": "DESC" if query_type == "MAX" else "ASC"
                    }]
                }
        
        return None
    
    def _build_limit_clause(self, normalized_intent: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """构建 LIMIT 子句"""
        # 默认限制返回条数
        query_type = normalized_intent.get("query_type")
        
        if query_type in ["MAX", "MIN"]:
            return {"limit": 1, "offset": 0}
        
        # 默认返回 100 条
        return {"limit": 100, "offset": 0}
    
    def _generate_sql_preview(self, semantic_skeleton: Dict[str, Any]) -> str:
        """生成 SQL 预览"""
        structure = semantic_skeleton.get("structure", {})
        query_type = semantic_skeleton.get("query_type", "SELECT")
        
        # 构建字段部分
        select = structure.get("select", {})
        fields_str = self._build_fields_string(select)
        
        # 构建表部分
        from_clause = structure.get("from", {})
        table_str = from_clause.get("table", "")
        
        # 构建 JOIN
        joins = structure.get("join", [])
        joins_str = self._build_joins_string(joins)
        
        # 构建 WHERE
        where = structure.get("where", {})
        where_str = self._build_where_string(where)
        
        # 构建 GROUP BY
        group_by = structure.get("group_by")
        group_by_str = self._build_group_by_string(group_by) if group_by else ""
        
        # 构建 ORDER BY
        order_by = structure.get("order_by")
        order_by_str = self._build_order_by_string(order_by) if order_by else ""
        
        # 构建 LIMIT
        limit = structure.get("limit")
        limit_str = self._build_limit_string(limit) if limit else ""
        
        # 组装 SQL
        sql = f"SELECT {fields_str} FROM {table_str}"
        
        if joins_str:
            sql += f" {joins_str}"
        if where_str:
            sql += f" WHERE {where_str}"
        if group_by_str:
            sql += f" GROUP BY {group_by_str}"
        if order_by_str:
            sql += f" ORDER BY {order_by_str}"
        if limit_str:
            sql += f" LIMIT {limit_str}"
        
        return sql.strip()
    
    def _build_fields_string(self, select: Dict[str, Any]) -> str:
        """构建字段字符串"""
        fields = select.get("fields", [])
        field_strs = []
        
        for field in fields:
            if "aggregation" in field:
                # 聚合字段
                agg = field["aggregation"]
                field_name = field["field"]
                alias = field.get("alias")
                
                if agg == "COUNT":
                    field_strs.append(f"COUNT({field_name})" + (f" AS {alias}" if alias else ""))
                elif agg == "SUM":
                    field_strs.append(f"SUM({field_name})" + (f" AS {alias}" if alias else ""))
                elif agg == "AVG":
                    field_strs.append(f"AVG({field_name})" + (f" AS {alias}" if alias else ""))
                elif agg == "MAX":
                    field_strs.append(f"MAX({field_name})" + (f" AS {alias}" if alias else ""))
                elif agg == "MIN":
                    field_strs.append(f"MIN({field_name})" + (f" AS {alias}" if alias else ""))
            else:
                # 普通字段
                table = field.get("table")
                field_name = field.get("field")
                alias = field.get("alias")
                
                if table and field_name != "*":
                    field_str = f"{table}.{field_name}"
                else:
                    field_str = field_name
                
                if alias:
                    field_str += f" AS {alias}"
                
                field_strs.append(field_str)
        
        return ", ".join(field_strs) if field_strs else "*"
    
    def _build_joins_string(self, joins: List[Dict[str, Any]]) -> str:
        """构建 JOIN 字符串"""
        join_strs = []
        
        for join in joins:
            join_type = join.get("type", "INNER JOIN")
            table = join.get("table")
            alias = join.get("alias")
            on = join.get("on", {})
            
            join_str = f"{join_type} {table}"
            if alias:
                join_str += f" {alias}"
            
            left_table = on.get("left_table")
            left_field = on.get("left_field")
            right_table = on.get("right_table")
            right_field = on.get("right_field")
            
            join_str += f" ON {left_table}.{left_field} = {right_table}.{right_field}"
            join_strs.append(join_str)
        
        return " ".join(join_strs)
    
    def _build_where_string(self, where: Dict[str, Any]) -> str:
        """构建 WHERE 字符串"""
        conditions = where.get("conditions", [])
        logic = where.get("logic", "AND")
        
        if not conditions:
            return ""
        
        condition_strs = []
        for condition in conditions:
            table = condition.get("table")
            field = condition.get("field")
            operator = condition.get("operator")
            value = condition.get("value")
            
            if table:
                field_ref = f"{table}.{field}"
            else:
                field_ref = field
            
            if operator == "BETWEEN" and isinstance(value, list) and len(value) == 2:
                condition_strs.append(f"{field_ref} BETWEEN {value[0]} AND {value[1]}")
            elif operator == "LIKE":
                condition_strs.append(f"{field_ref} LIKE '%{value}%'")
            elif isinstance(value, str):
                condition_strs.append(f"{field_ref} {operator} '{value}'")
            else:
                condition_strs.append(f"{field_ref} {operator} {value}")
        
        return f" {logic} ".join(condition_strs)
    
    def _build_group_by_string(self, group_by: Dict[str, Any]) -> str:
        """构建 GROUP BY 字符串"""
        fields = group_by.get("fields", [])
        field_strs = []
        
        for field in fields:
            table = field.get("table")
            field_name = field.get("field")
            
            if table:
                field_strs.append(f"{table}.{field_name}")
            else:
                field_strs.append(field_name)
        
        return ", ".join(field_strs)
    
    def _build_order_by_string(self, order_by: Dict[str, Any]) -> str:
        """构建 ORDER BY 字符串"""
        fields = order_by.get("fields", [])
        field_strs = []
        
        for field in fields:
            table = field.get("table")
            field_name = field.get("field")
            direction = field.get("direction", "ASC")
            
            if table:
                field_strs.append(f"{table}.{field_name} {direction}")
            else:
                field_strs.append(f"{field_name} {direction}")
        
        return ", ".join(field_strs)
    
    def _build_limit_string(self, limit: Dict[str, Any]) -> str:
        """构建 LIMIT 字符串"""
        limit_val = limit.get("limit")
        offset = limit.get("offset", 0)
        
        if offset > 0:
            return f"{limit_val} OFFSET {offset}"
        return str(limit_val)
    
    def _get_table_alias(self, table_name: Optional[str]) -> str:
        """获取表别名"""
        if not table_name:
            return "t"
        
        alias_map = {
            "employees": "e",
            "departments": "d",
            "attendance": "a",
            "performance": "p",
            "leaves": "l"
        }
        return alias_map.get(table_name, table_name[0] if table_name else "t")
    
    def _get_aggregation_alias(self, aggregation: str) -> str:
        """获取聚合别名"""
        alias_map = {
            "COUNT": "count",
            "SUM": "total",
            "AVG": "average",
            "MAX": "max_value",
            "MIN": "min_value"
        }
        return alias_map.get(aggregation, "result")
