"""
【1】意图归一化层
将用户的自然语言查询归一化为标准查询意图
"""

import re
from typing import Dict, Any, Optional, List
from enum import Enum


class QueryType(Enum):
    """查询类型枚举"""
    SELECT = "SELECT"           # 查询数据
    COUNT = "COUNT"             # 统计数量
    SUM = "SUM"                 # 求和
    AVG = "AVG"                 # 平均值
    MAX = "MAX"                 # 最大值
    MIN = "MIN"                 # 最小值
    GROUP_BY = "GROUP_BY"       # 分组统计
    JOIN = "JOIN"               # 关联查询


class IntentNormalizer:
    """意图归一化器"""
    
    # 查询类型关键词映射
    QUERY_TYPE_PATTERNS = {
        QueryType.COUNT: [
            r"有多少", r"数量", r"个数", r"统计.*数", r"共.*几", 
            r"一共", r"总共", r"计数", r"多少(人|个|条)"
        ],
        QueryType.SUM: [
            r"总和", r"总计", r"合计", r"一共.*多少", r"总共.*多少",
            r"求和", r"累计"
        ],
        QueryType.AVG: [
            r"平均", r"均值", r"人均", r"每个人.*多少"
        ],
        QueryType.MAX: [
            r"最大", r"最高", r"最多", r"top", r"排名.*前"
        ],
        QueryType.MIN: [
            r"最小", r"最低", r"最少"
        ],
        QueryType.GROUP_BY: [
            r"按.*分组", r"按.*统计", r"各.*的", r"每个.*的",
            r"分别", r"分布", r"占比"
        ],
        QueryType.JOIN: [
            r"和.*一起", r"同时.*和", r"关联", r"连同"
        ]
    }
    
    # 条件关键词
    CONDITION_PATTERNS = {
        "equal": [r"等于", r"是", r"为", r"在"],
        "not_equal": [r"不等于", r"不是", r"非"],
        "greater": [r"大于", r"超过", r"高于", r"多于", r"以上"],
        "less": [r"小于", r"低于", r"少于", r"以下", r"不足"],
        "between": [r"在.*之间", r"从.*到", r"范围"],
        "like": [r"包含", r"有", r"像", r"类似"],
        "in": [r"在.*中", r"属于", r"其中之一"]
    }
    
    def __init__(self):
        self.compiled_patterns = self._compile_patterns()
    
    def _compile_patterns(self) -> Dict[str, Any]:
        """编译正则表达式模式"""
        compiled = {
            "query_types": {},
            "conditions": {}
        }
        
        for qtype, patterns in self.QUERY_TYPE_PATTERNS.items():
            compiled["query_types"][qtype] = [re.compile(p) for p in patterns]
        
        for op, patterns in self.CONDITION_PATTERNS.items():
            compiled["conditions"][op] = [re.compile(p) for p in patterns]
        
        return compiled
    
    def normalize(self, query: str, intent_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        归一化用户查询
        
        Args:
            query: 用户原始查询
            intent_result: 意图识别结果
            
        Returns:
            归一化后的查询结构
        """
        normalized = {
            "original_query": query,
            "agent": intent_result.get("agent"),
            "intent": intent_result.get("intent"),
            "query_type": self._detect_query_type(query),
            "confidence": intent_result.get("confidence", 0),
            "operation": self._determine_operation(query, intent_result),
            "time_context": self._extract_time_context(query),
            "aggregation": None,
            "group_by": None
        }
        
        # 检测聚合和分组
        if normalized["query_type"] in [QueryType.GROUP_BY]:
            normalized["group_by"] = self._detect_group_by(query)
        
        if normalized["query_type"] in [QueryType.COUNT, QueryType.SUM, QueryType.AVG, QueryType.MAX, QueryType.MIN]:
            normalized["aggregation"] = normalized["query_type"].value
        
        return normalized
    
    def _detect_query_type(self, query: str) -> QueryType:
        """检测查询类型"""
        query = query.lower()
        
        # 按优先级检测
        for qtype in [QueryType.GROUP_BY, QueryType.COUNT, QueryType.SUM, 
                      QueryType.AVG, QueryType.MAX, QueryType.MIN, QueryType.JOIN]:
            patterns = self.compiled_patterns["query_types"].get(qtype, [])
            for pattern in patterns:
                if pattern.search(query):
                    return qtype
        
        return QueryType.SELECT
    
    def _determine_operation(self, query: str, intent_result: Dict[str, Any]) -> Dict[str, Any]:
        """确定操作类型"""
        agent = intent_result.get("agent", "")
        intent = intent_result.get("intent", "")
        
        # 根据 Agent 和 Intent 确定操作
        operation_map = {
            "EmployeeAssistant": {
                "salary_query": {"action": "query", "target": "salary", "table": "employees"},
                "leave_apply": {"action": "insert", "target": "leave", "table": "leaves"},
                "certificate": {"action": "query", "target": "certificate", "table": "employees"},
                "welfare": {"action": "query", "target": "welfare", "table": "employees"},
                "process": {"action": "query", "target": "process", "table": None}
            },
            "HROfficeAssistant": {
                "staff_info": {"action": "query", "target": "employee_info", "table": "employees"},
                "attendance": {"action": "query", "target": "attendance", "table": "attendance"},
                "performance": {"action": "query", "target": "performance", "table": "performance"},
                "payroll": {"action": "query", "target": "payroll", "table": "employees"},
                "policy": {"action": "query", "target": "policy", "table": None}
            },
            "RecruitmentAssistant": {
                "resume_filter": {"action": "query", "target": "resume", "table": None},
                "interview": {"action": "query", "target": "interview", "table": None},
                "offer": {"action": "query", "target": "offer", "table": None},
                "channel": {"action": "query", "target": "channel", "table": None},
                "candidate": {"action": "query", "target": "candidate", "table": None}
            },
            "DecisionAssistant": {
                "manpower_analysis": {"action": "analyze", "target": "manpower", "table": "employees"},
                "turnover_analysis": {"action": "analyze", "target": "turnover", "table": "employees"},
                "org_analysis": {"action": "analyze", "target": "organization", "table": "departments"},
                "budget": {"action": "query", "target": "budget", "table": None},
                "risk": {"action": "analyze", "target": "risk", "table": None}
            }
        }
        
        return operation_map.get(agent, {}).get(intent, {"action": "query", "target": "unknown", "table": None})
    
    def _extract_time_context(self, query: str) -> Optional[Dict[str, Any]]:
        """提取时间上下文"""
        time_patterns = {
            "this_month": [r"本月", r"这个月", r"当月"],
            "last_month": [r"上月", r"上个月"],
            "this_quarter": [r"本季度", r"这个季度", r"当季"],
            "this_year": [r"今年", r"本年度", r"当年"],
            "last_year": [r"去年", r"上一年"],
            "recent": [r"最近", r"近期", r"近来"]
        }
        
        query = query.lower()
        for time_type, patterns in time_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    return {"type": time_type, "description": pattern}
        
        return None
    
    def _detect_group_by(self, query: str) -> Optional[List[str]]:
        """检测分组字段"""
        # 常见的分组维度
        group_patterns = {
            "department": [r"按部门", r"各部门", r"分部门"],
            "gender": [r"按性别", r"男女", r"分性别"],
            "position": [r"按职位", r"各职位", r"分职位"],
            "age": [r"按年龄", r"年龄段", r"分年龄"],
            "status": [r"按状态", r"各状态"]
        }
        
        query = query.lower()
        groups = []
        for field, patterns in group_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    groups.append(field)
                    break
        
        return groups if groups else None
