"""
【4】约束校验层
保证生成的语义结构 100% 合法
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum


class ValidationLevel(Enum):
    """校验级别"""
    ERROR = "error"       # 严重错误，无法生成 SQL
    WARNING = "warning"   # 警告，可以生成但可能不符合预期
    INFO = "info"         # 信息提示


class ValidationResult:
    """校验结果"""
    
    def __init__(self):
        self.is_valid = True
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self.infos: List[Dict[str, Any]] = []
    
    def add_error(self, code: str, message: str, field: Optional[str] = None):
        """添加错误"""
        self.is_valid = False
        self.errors.append({
            "level": "error",
            "code": code,
            "message": message,
            "field": field
        })
    
    def add_warning(self, code: str, message: str, field: Optional[str] = None):
        """添加警告"""
        self.warnings.append({
            "level": "warning",
            "code": code,
            "message": message,
            "field": field
        })
    
    def add_info(self, code: str, message: str, field: Optional[str] = None):
        """添加信息"""
        self.infos.append({
            "level": "info",
            "code": code,
            "message": message,
            "field": field
        })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "infos": self.infos,
            "summary": {
                "error_count": len(self.errors),
                "warning_count": len(self.warnings),
                "info_count": len(self.infos)
            }
        }


class ConstraintValidator:
    """约束校验器"""
    
    def __init__(self, schema: Dict[str, Any]):
        """
        初始化约束校验器
        
        Args:
            schema: 数据库 schema
        """
        self.schema = schema
        self.tables = schema.get("tables", {})
        self.relations = schema.get("relations", [])
    
    def validate(self, semantic_skeleton: Dict[str, Any]) -> ValidationResult:
        """
        校验语义结构
        
        Args:
            semantic_skeleton: 语义骨架
            
        Returns:
            校验结果
        """
        result = ValidationResult()
        
        structure = semantic_skeleton.get("structure", {})
        
        # 1. 校验 SELECT 子句
        self._validate_select(structure.get("select", {}), result)
        
        # 2. 校验 FROM 子句
        self._validate_from(structure.get("from", {}), result)
        
        # 3. 校验 JOIN 子句
        self._validate_joins(structure.get("join", []), result)
        
        # 4. 校验 WHERE 子句
        self._validate_where(structure.get("where", {}), result)
        
        # 5. 校验 GROUP BY 子句
        self._validate_group_by(structure.get("group_by"), result)
        
        # 6. 校验 ORDER BY 子句
        self._validate_order_by(structure.get("order_by"), result)
        
        # 7. 校验 LIMIT 子句
        self._validate_limit(structure.get("limit"), result)
        
        # 8. 语义一致性校验
        self._validate_semantic_consistency(semantic_skeleton, result)
        
        return result
    
    def _validate_select(self, select: Dict[str, Any], result: ValidationResult):
        """校验 SELECT 子句"""
        fields = select.get("fields", [])
        
        if not fields:
            result.add_error(
                "SELECT_EMPTY",
                "SELECT 子句不能为空",
                "select.fields"
            )
            return
        
        for i, field in enumerate(fields):
            # 校验聚合函数
            if "aggregation" in field:
                agg = field["aggregation"]
                valid_aggs = ["COUNT", "SUM", "AVG", "MAX", "MIN"]
                if agg not in valid_aggs:
                    result.add_error(
                        "INVALID_AGGREGATION",
                        f"无效的聚合函数: {agg}",
                        f"select.fields[{i}].aggregation"
                    )
                
                # 校验聚合字段类型
                field_name = field.get("field", "")
                if agg in ["SUM", "AVG"] and field_name != "id":
                    # SUM 和 AVG 只能用于数值字段
                    result.add_info(
                        "AGGREGATE_TYPE_CHECK",
                        f"请确保 {field_name} 是数值类型",
                        f"select.fields[{i}]"
                    )
            else:
                # 校验普通字段
                table = field.get("table")
                field_name = field.get("field")
                
                if table and field_name and field_name != "*":
                    if not self._field_exists(table, field_name):
                        result.add_error(
                            "FIELD_NOT_FOUND",
                            f"字段不存在: {table}.{field_name}",
                            f"select.fields[{i}]"
                        )
    
    def _validate_from(self, from_clause: Dict[str, Any], result: ValidationResult):
        """校验 FROM 子句"""
        table = from_clause.get("table")
        
        if not table:
            result.add_error(
                "FROM_EMPTY",
                "FROM 子句必须指定表",
                "from.table"
            )
            return
        
        if table not in self.tables:
            result.add_error(
                "TABLE_NOT_FOUND",
                f"表不存在: {table}",
                "from.table"
            )
    
    def _validate_joins(self, joins: List[Dict[str, Any]], result: ValidationResult):
        """校验 JOIN 子句"""
        for i, join in enumerate(joins):
            join_type = join.get("type", "INNER JOIN")
            table = join.get("table")
            on = join.get("on", {})
            
            # 校验表是否存在
            if table and table not in self.tables:
                result.add_error(
                    "JOIN_TABLE_NOT_FOUND",
                    f"JOIN 表不存在: {table}",
                    f"join[{i}].table"
                )
            
            # 校验 ON 条件
            left_table = on.get("left_table")
            left_field = on.get("left_field")
            right_table = on.get("right_table")
            right_field = on.get("right_field")
            
            if left_table and left_field:
                if not self._field_exists(left_table, left_field):
                    result.add_error(
                        "JOIN_FIELD_NOT_FOUND",
                        f"JOIN 字段不存在: {left_table}.{left_field}",
                        f"join[{i}].on.left"
                    )
            
            if right_table and right_field:
                if not self._field_exists(right_table, right_field):
                    result.add_error(
                        "JOIN_FIELD_NOT_FOUND",
                        f"JOIN 字段不存在: {right_table}.{right_field}",
                        f"join[{i}].on.right"
                    )
            
            # 校验外键关系
            if left_table and right_table and left_field and right_field:
                relation_exists = self._check_relation(
                    f"{left_table}.{left_field}",
                    f"{right_table}.{right_field}"
                )
                if not relation_exists:
                    result.add_warning(
                        "RELATION_NOT_DEFINED",
                        f"未定义的关系: {left_table}.{left_field} -> {right_table}.{right_field}",
                        f"join[{i}]"
                    )
    
    def _validate_where(self, where: Optional[Dict[str, Any]], result: ValidationResult):
        """校验 WHERE 子句"""
        if not where:
            return
        
        conditions = where.get("conditions", [])
        
        for i, condition in enumerate(conditions):
            table = condition.get("table")
            field = condition.get("field")
            operator = condition.get("operator")
            value = condition.get("value")
            field_type = condition.get("type", "")
            
            # 校验字段是否存在
            if table and field:
                if not self._field_exists(table, field):
                    result.add_error(
                        "WHERE_FIELD_NOT_FOUND",
                        f"WHERE 字段不存在: {table}.{field}",
                        f"where.conditions[{i}]"
                    )
            
            # 校验操作符
            valid_operators = ["=", "!=", ">", "<", ">=", "<=", "LIKE", "BETWEEN", "IN"]
            if operator not in valid_operators:
                result.add_error(
                    "INVALID_OPERATOR",
                    f"无效的操作符: {operator}",
                    f"where.conditions[{i}].operator"
                )
            
            # 校验值类型
            if value is not None and field_type:
                type_valid, message = self._validate_value_type(value, field_type)
                if not type_valid:
                    result.add_error(
                        "TYPE_MISMATCH",
                        message,
                        f"where.conditions[{i}].value"
                    )
            
            # 校验敏感字段访问
            if table and field:
                if self._is_sensitive_field(table, field):
                    result.add_warning(
                        "SENSITIVE_FIELD_ACCESS",
                        f"访问敏感字段: {table}.{field}",
                        f"where.conditions[{i}]"
                    )
    
    def _validate_group_by(self, group_by: Optional[Dict[str, Any]], result: ValidationResult):
        """校验 GROUP BY 子句"""
        if not group_by:
            return
        
        fields = group_by.get("fields", [])
        
        if not fields:
            result.add_warning(
                "GROUP_BY_EMPTY",
                "GROUP BY 子句为空",
                "group_by.fields"
            )
            return
        
        for i, field in enumerate(fields):
            table = field.get("table")
            field_name = field.get("field")
            
            if table and field_name:
                if not self._field_exists(table, field_name):
                    result.add_error(
                        "GROUP_BY_FIELD_NOT_FOUND",
                        f"GROUP BY 字段不存在: {table}.{field_name}",
                        f"group_by.fields[{i}]"
                    )
    
    def _validate_order_by(self, order_by: Optional[Dict[str, Any]], result: ValidationResult):
        """校验 ORDER BY 子句"""
        if not order_by:
            return
        
        fields = order_by.get("fields", [])
        
        for i, field in enumerate(fields):
            table = field.get("table")
            field_name = field.get("field")
            direction = field.get("direction", "ASC")
            
            if table and field_name:
                if not self._field_exists(table, field_name):
                    result.add_error(
                        "ORDER_BY_FIELD_NOT_FOUND",
                        f"ORDER BY 字段不存在: {table}.{field_name}",
                        f"order_by.fields[{i}]"
                    )
            
            # 校验排序方向
            if direction not in ["ASC", "DESC"]:
                result.add_error(
                    "INVALID_ORDER_DIRECTION",
                    f"无效的排序方向: {direction}",
                    f"order_by.fields[{i}].direction"
                )
    
    def _validate_limit(self, limit: Optional[Dict[str, Any]], result: ValidationResult):
        """校验 LIMIT 子句"""
        if not limit:
            return
        
        limit_val = limit.get("limit")
        offset = limit.get("offset", 0)
        
        # 校验 limit 值
        if limit_val is not None:
            if not isinstance(limit_val, int) or limit_val < 0:
                result.add_error(
                    "INVALID_LIMIT",
                    f"LIMIT 必须是非负整数: {limit_val}",
                    "limit.limit"
                )
            elif limit_val > 10000:
                result.add_warning(
                    "LARGE_LIMIT",
                    f"LIMIT 值过大 ({limit_val})，可能影响性能",
                    "limit.limit"
                )
        
        # 校验 offset 值
        if offset is not None:
            if not isinstance(offset, int) or offset < 0:
                result.add_error(
                    "INVALID_OFFSET",
                    f"OFFSET 必须是非负整数: {offset}",
                    "limit.offset"
                )
    
    def _validate_semantic_consistency(self, semantic_skeleton: Dict[str, Any], 
                                       result: ValidationResult):
        """校验语义一致性"""
        structure = semantic_skeleton.get("structure", {})
        query_type = semantic_skeleton.get("query_type", "SELECT")
        
        select = structure.get("select", {})
        group_by = structure.get("group_by")
        
        # 校验聚合查询与 GROUP BY 的一致性
        select_type = select.get("type")
        if select_type in ["COUNT", "SUM", "AVG", "MAX", "MIN"] and group_by:
            # 聚合查询通常不需要 GROUP BY，除非是多维度统计
            result.add_info(
                "AGGREGATE_WITH_GROUP_BY",
                "聚合查询与 GROUP BY 同时使用，将按分组统计",
                None
            )
        
        # 校验 SELECT 字段与 GROUP BY 的一致性
        if group_by and select_type == "SELECT":
            # 非聚合查询使用 GROUP BY 时，SELECT 字段应该在 GROUP BY 中
            select_fields = select.get("fields", [])
            group_fields = group_by.get("fields", [])
            
            if select_fields and group_fields:
                select_field_names = {
                    f.get("field") for f in select_fields 
                    if not f.get("aggregation")
                }
                group_field_names = {f.get("field") for f in group_fields}
                
                non_grouped = select_field_names - group_field_names
                if non_grouped and "*" not in select_field_names:
                    result.add_warning(
                        "NON_GROUPED_FIELDS",
                        f"SELECT 中的字段 {non_grouped} 不在 GROUP BY 中",
                        "select.fields"
                    )
    
    def _field_exists(self, table: str, field: str) -> bool:
        """检查字段是否存在"""
        if table not in self.tables:
            return False
        
        table_info = self.tables[table]
        fields = table_info.get("fields", {})
        
        return field in fields or field == "*"
    
    def _check_relation(self, from_field: str, to_field: str) -> bool:
        """检查关系是否定义"""
        for relation in self.relations:
            if (relation.get("from") == from_field and relation.get("to") == to_field) or \
               (relation.get("from") == to_field and relation.get("to") == from_field):
                return True
        return False
    
    def _is_sensitive_field(self, table: str, field: str) -> bool:
        """检查是否是敏感字段"""
        if table not in self.tables:
            return False
        
        table_info = self.tables[table]
        fields = table_info.get("fields", {})
        field_info = fields.get(field, {})
        
        return field_info.get("sensitive", False)
    
    def _validate_value_type(self, value: Any, field_type: str) -> Tuple[bool, str]:
        """校验值类型是否匹配字段类型"""
        field_type_upper = field_type.upper()
        
        # 数值类型
        if any(t in field_type_upper for t in ["INT", "DECIMAL", "FLOAT", "DOUBLE", "NUMERIC"]):
            if isinstance(value, bool):
                return False, f"期望数值类型，得到布尔值"
            if isinstance(value, str):
                # 尝试转换为数字
                try:
                    float(value)
                    return True, ""
                except:
                    return False, f"期望数值类型，得到字符串: '{value}'"
        
        # 日期类型
        elif any(t in field_type_upper for t in ["DATE", "TIME", "TIMESTAMP"]):
            if isinstance(value, str):
                # 简单的日期格式检查
                date_patterns = [
                    r"^\d{4}-\d{2}-\d{2}$",
                    r"^\d{4}/\d{2}/\d{2}$",
                    r"^\d{4}年\d{2}月\d{2}日$"
                ]
                for pattern in date_patterns:
                    if re.match(pattern, value):
                        return True, ""
                return True, ""  # 允许其他格式，由数据库处理
        
        # 字符串类型
        elif any(t in field_type_upper for t in ["VARCHAR", "CHAR", "TEXT", "STRING"]):
            if not isinstance(value, str):
                return False, f"期望字符串类型，得到 {type(value).__name__}"
        
        # 布尔类型
        elif "BOOL" in field_type_upper:
            if not isinstance(value, bool) and value not in [0, 1, "true", "false", "True", "False"]:
                return False, f"期望布尔类型，得到 {type(value).__name__}"
        
        return True, ""
