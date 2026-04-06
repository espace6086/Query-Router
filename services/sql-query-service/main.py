#!/usr/bin/env python3
"""
SQL查询服务 - 合并版
整合 sql-semantics 和 sql-execution-service 的功能
提供完整的自然语言到SQL执行流程
"""

import os
import json
import logging
import time
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
import httpx
import psycopg2
from psycopg2.extras import RealDictCursor

# 导入核心模块
from core.intent_normalizer import IntentNormalizer
from core.entity_extractor import EntityExtractor
from core.semantic_structurer import SemanticStructurer
from core.constraint_validator import ConstraintValidator
from core.sql_executor import SQLExecutor

# ============== 日志配置 ==============
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("sql-query-service")

# ============== 路径配置 ==============
BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "config"
SCHEMA_PATH = CONFIG_DIR / "db_schema.json"

# ============== 服务配置 ==============
INTENT_SERVICE_URL = os.getenv("INTENT_SERVICE_URL", "http://localhost:8002")
SQL_GENERATOR_URL = os.getenv("SQL_GENERATOR_URL", "http://localhost:8004")
SERVICE_PORT = int(os.getenv("SQL_QUERY_PORT", "8010"))

# ============== 全局组件 ==============
intent_normalizer: Optional[IntentNormalizer] = None
entity_extractor: Optional[EntityExtractor] = None
semantic_structurer: Optional[SemanticStructurer] = None
constraint_validator: Optional[ConstraintValidator] = None
sql_executor: Optional[SQLExecutor] = None

# ============== 数据模型 ==============
class QueryRequest(BaseModel):
    query: str = Field(..., description="用户自然语言查询")
    skip_intent: bool = Field(False, description="是否跳过意图识别")
    intent_result: Optional[Dict[str, Any]] = Field(None, description="预定义的意图结果")
    execute_sql: bool = Field(True, description="是否执行生成的SQL")
    max_rows: int = Field(100, description="最大返回行数")


class SemanticResponse(BaseModel):
    success: bool
    query: str
    semantic_structure: Optional[Dict[str, Any]] = None
    sql_preview: Optional[str] = None
    validation: Optional[Dict[str, Any]] = None
    processing_time_ms: float
    error: Optional[str] = None


class SQLExecutionResponse(BaseModel):
    success: bool
    query: str
    sql: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    is_valid: bool = False
    validation: Optional[Dict[str, Any]] = None
    semantic_structure: Optional[Dict[str, Any]] = None
    processing_time_ms: float
    error: Optional[str] = None


class DirectSQLRequest(BaseModel):
    sql: str = Field(..., description="SQL语句")
    params: Optional[List[Any]] = Field(None, description="SQL参数")
    max_rows: int = Field(100, description="最大返回行数")


# ============== FastAPI 应用 ==============
app = FastAPI(
    title="SQL查询服务",
    description="整合语义理解和SQL执行的统一服务",
    version="2.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== 生命周期管理 ==============
@app.on_event("startup")
async def startup_event():
    """服务启动时初始化组件"""
    global intent_normalizer, entity_extractor, semantic_structurer, constraint_validator, sql_executor
    
    logger.info("=" * 60)
    logger.info("🚀 SQL查询服务启动中...")
    logger.info("=" * 60)
    
    # 初始化语义理解组件
    intent_normalizer = IntentNormalizer()
    logger.info("✅ 【1】意图归一化层初始化完成")
    
    entity_extractor = EntityExtractor(str(SCHEMA_PATH))
    logger.info("✅ 【2】实体提取层初始化完成")
    
    semantic_structurer = SemanticStructurer()
    logger.info("✅ 【3】语义结构化层初始化完成")
    
    # 加载 schema 用于校验
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)
    constraint_validator = ConstraintValidator(schema)
    logger.info("✅ 【4】约束校验层初始化完成")
    
    # 初始化 SQL 执行器
    sql_executor = SQLExecutor()
    logger.info("✅ 【5】SQL执行器初始化完成")
    
    logger.info("=" * 60)
    logger.info(f"🌐 服务运行在端口: {SERVICE_PORT}")
    logger.info("=" * 60)


# ============== 辅助函数 ==============
async def _call_intent_service(query: str) -> Dict[str, Any]:
    """调用意图识别服务"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{INTENT_SERVICE_URL}/analyze",
                json={"text": query},
                timeout=5.0
            )
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"意图服务返回错误: {response.status_code}")
                return {"intent": "数据查询", "confidence": 0.5}
    except Exception as e:
        logger.warning(f"调用意图服务失败: {str(e)}")
        return {"intent": "数据查询", "confidence": 0.5}


# ============== API 端点 ==============
@app.get("/health")
async def health_check():
    """健康检查"""
    db_connected = False
    if sql_executor:
        try:
            db_info = sql_executor.get_database_info()
            db_connected = db_info.get('success', False)
        except:
            pass
    
    return {
        "status": "healthy",
        "service": "sql-query-service",
        "layers": {
            "intent_normalizer": intent_normalizer is not None,
            "entity_extractor": entity_extractor is not None,
            "semantic_structurer": semantic_structurer is not None,
            "constraint_validator": constraint_validator is not None,
            "sql_executor": sql_executor is not None,
            "database_connected": db_connected
        }
    }


@app.post("/analyze", response_model=SemanticResponse)
async def analyze_query(request: QueryRequest):
    """
    分析用户查询，生成标准语义结构（原 sql-semantics 功能）
    """
    start_time = time.time()
    
    try:
        query = request.query
        logger.info(f"📥 收到查询: {query}")
        
        # ========== 【1】意图归一化层 ==========
        logger.info("【1】意图归一化层 - 处理中...")
        
        if request.skip_intent and request.intent_result:
            intent_result = request.intent_result
            logger.info(f"   使用预定义意图: {intent_result}")
        else:
            intent_result = await _call_intent_service(query)
            logger.info(f"   意图识别结果: {intent_result}")
        
        normalized_intent = intent_normalizer.normalize(query, intent_result)
        logger.info(f"   归一化意图: {normalized_intent}")
        
        # ========== 【2】实体提取层 ==========
        logger.info("【2】实体提取层 - 处理中...")
        entities = entity_extractor.extract(query, normalized_intent)
        logger.info(f"   提取实体: {entities}")
        
        # ========== 【3】语义结构化层 ==========
        logger.info("【3】语义结构化层 - 处理中...")
        semantic_skeleton = semantic_structurer.structure(normalized_intent, entities)
        logger.info(f"   语义骨架生成完成")
        
        # ========== 【4】约束校验层 ==========
        logger.info("【4】约束校验层 - 处理中...")
        validation_result = constraint_validator.validate(semantic_skeleton)
        validation_dict = validation_result.to_dict()
        logger.info(f"   校验结果: {validation_dict['summary']}")
        
        if not validation_result.is_valid:
            logger.warning(f"⚠️ 语义结构校验失败: {validation_result.errors}")
        
        processing_time = (time.time() - start_time) * 1000
        
        return SemanticResponse(
            success=True,
            query=query,
            semantic_structure=semantic_skeleton,
            sql_preview=semantic_skeleton.get("sql_preview"),
            validation=validation_dict,
            processing_time_ms=round(processing_time, 2)
        )
        
    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        logger.error(f"❌ 处理失败: {str(e)}")
        
        return SemanticResponse(
            success=False,
            query=request.query,
            processing_time_ms=round(processing_time, 2),
            error=str(e)
        )


@app.post("/generate-sql")
async def generate_sql(request: QueryRequest):
    """
    生成 SQL 语句（基于语义结构）
    """
    start_time = time.time()
    
    # 第一步：先分析查询，生成语义结构
    analysis = await analyze_query(request)
    
    if not analysis.success:
        return {
            "success": False,
            "query": request.query,
            "error": analysis.error,
            "processing_time_ms": round((time.time() - start_time) * 1000, 2)
        }
    
    semantic_structure = analysis.semantic_structure
    
    # 第二步：调用 SQL生成服务
    logger.info(f"🔄 调用SQL生成服务: {SQL_GENERATOR_URL}")
    try:
        async with httpx.AsyncClient() as client:
            sql_response = await client.post(
                f"{SQL_GENERATOR_URL}/generate",
                json={
                    "query": request.query,
                    "semantic_structure": semantic_structure
                },
                timeout=30.0
            )
            
            if sql_response.status_code == 200:
                sql_result = sql_response.json()
                logger.info(f"✅ SQL生成服务响应成功")
                
                processing_time = (time.time() - start_time) * 1000
                
                return {
                    "success": True,
                    "query": request.query,
                    "sql": sql_result.get("result", {}).get("sql", semantic_structure.get("sql_preview")),
                    "is_valid": analysis.validation.get("is_valid", False),
                    "validation": analysis.validation,
                    "semantic_structure": semantic_structure,
                    "sql_generator_result": sql_result,
                    "processing_time_ms": round(processing_time, 2)
                }
            else:
                logger.error(f"❌ SQL生成服务返回错误: {sql_response.status_code}")
                return {
                    "success": True,
                    "query": request.query,
                    "sql": semantic_structure.get("sql_preview"),
                    "is_valid": analysis.validation.get("is_valid", False),
                    "validation": analysis.validation,
                    "semantic_structure": semantic_structure,
                    "warning": f"SQL生成服务错误({sql_response.status_code})，使用本地预览SQL",
                    "processing_time_ms": round((time.time() - start_time) * 1000, 2)
                }
    except Exception as e:
        logger.error(f"❌ 调用SQL生成服务失败: {str(e)}")
        return {
            "success": True,
            "query": request.query,
            "sql": semantic_structure.get("sql_preview"),
            "is_valid": analysis.validation.get("is_valid", False),
            "validation": analysis.validation,
            "semantic_structure": semantic_structure,
            "warning": f"SQL生成服务调用失败: {str(e)}，使用本地预览SQL",
            "processing_time_ms": round((time.time() - start_time) * 1000, 2)
        }


@app.post("/query", response_model=SQLExecutionResponse)
async def execute_natural_language_query(request: QueryRequest):
    """
    完整流程：自然语言 -> 语义分析 -> SQL生成 -> SQL执行
    """
    start_time = time.time()
    
    try:
        # 第一步：生成 SQL
        sql_result = await generate_sql(request)
        
        if not sql_result.get("success"):
            return SQLExecutionResponse(
                success=False,
                query=request.query,
                error=sql_result.get("error", "SQL生成失败"),
                processing_time_ms=round((time.time() - start_time) * 1000, 2)
            )
        
        sql = sql_result.get("sql")
        if not sql:
            return SQLExecutionResponse(
                success=False,
                query=request.query,
                error="生成的SQL为空",
                processing_time_ms=round((time.time() - start_time) * 1000, 2)
            )
        
        # 第二步：执行 SQL（如果请求要求）
        execution_result = None
        if request.execute_sql and sql_executor:
            logger.info(f"🔄 执行SQL: {sql[:100]}...")
            execution_result = sql_executor.execute_sql(sql, max_rows=request.max_rows)
            logger.info(f"✅ SQL执行完成: {execution_result.get('success')}")
        
        processing_time = (time.time() - start_time) * 1000
        
        return SQLExecutionResponse(
            success=True,
            query=request.query,
            sql=sql,
            execution_result=execution_result,
            is_valid=sql_result.get("is_valid", False),
            validation=sql_result.get("validation"),
            semantic_structure=sql_result.get("semantic_structure"),
            processing_time_ms=round(processing_time, 2)
        )
        
    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        logger.error(f"❌ 查询执行失败: {str(e)}")
        
        return SQLExecutionResponse(
            success=False,
            query=request.query,
            error=str(e),
            processing_time_ms=round(processing_time, 2)
        )


@app.post("/execute")
async def execute_sql_direct(request: DirectSQLRequest):
    """
    直接执行 SQL 语句（原 sql-execution-service 功能）
    """
    if not sql_executor:
        raise HTTPException(status_code=500, detail="SQL执行器未初始化")
    
    try:
        result = sql_executor.execute_sql(
            request.sql, 
            params=request.params,
            max_rows=request.max_rows
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/execute/batch")
async def execute_sql_batch(requests: List[DirectSQLRequest]):
    """
    批量执行 SQL 语句
    """
    if not sql_executor:
        raise HTTPException(status_code=500, detail="SQL执行器未初始化")
    
    results = []
    for i, req in enumerate(requests):
        try:
            result = sql_executor.execute_sql(
                req.sql,
                params=req.params,
                max_rows=req.max_rows
            )
            result['index'] = i
            results.append(result)
        except Exception as e:
            results.append({
                'index': i,
                'success': False,
                'error_message': str(e)
            })
    
    return {
        'success': True,
        'results': results,
        'total_queries': len(requests),
        'successful_queries': sum(1 for r in results if r.get('success'))
    }


@app.get("/schema")
async def get_schema():
    """获取数据库 schema"""
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema = json.load(f)
        return {
            "success": True,
            "schema": schema
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/database/info")
async def get_database_info():
    """获取数据库信息"""
    if not sql_executor:
        raise HTTPException(status_code=500, detail="SQL执行器未初始化")
    
    try:
        result = sql_executor.get_database_info()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/database/tables")
async def get_tables_info():
    """获取数据库表信息"""
    if not sql_executor:
        raise HTTPException(status_code=500, detail="SQL执行器未初始化")
    
    try:
        result = sql_executor.get_tables_info()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=SERVICE_PORT)
