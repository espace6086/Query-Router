#!/usr/bin/env python3
"""
意图识别智能体微服务 - 热更新版本
支持配置文件修改后自动重新加载，无需重启服务
"""

import os
import json
import time
import logging
from typing import Optional, Dict, Tuple, Any
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import uvicorn
import httpx

# ============== 日志配置 ==============
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("intent-service")

# ============== 路径配置 ==============
BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "config"
INTENT_PATH = CONFIG_DIR / "intent_examples.json"
RULE_PATH = CONFIG_DIR / "rules.json"

# ============== 本地模型路径 ==============
# 本地模型目录，相对于 BASE_DIR
LOCAL_MODEL_DIR = BASE_DIR / "models" / "paraphrase-multilingual-MiniLM-L12-v2"
# 是否使用本地模型（默认启用）
USE_LOCAL_MODEL = os.getenv("USE_LOCAL_MODEL", "true").lower() == "true"

# ============== 服务配置 ==============
SQL_SEMANTICS_URL = os.getenv("SQL_SEMANTICS_URL", "http://localhost:8010")

# ============== 全局缓存（用于热更新） ==============
intent_examples: Optional[Dict] = None
rule_mapping: Optional[Dict] = None
vector_db: Optional[Dict] = None
model: Optional[SentenceTransformer] = None

# 文件最后修改时间
last_mtime = {
    "intent": 0,
    "rule": 0
}

# 模型配置
MODEL_NAME = os.getenv("INTENT_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
SEMANTIC_THRESHOLD = float(os.getenv("SEMANTIC_THRESHOLD", "0.5"))

# ============== 数据模型 ==============
class QueryRequest(BaseModel):
    query: str = Field(..., description="用户查询")


class IntentResponse(BaseModel):
    agent: str
    intent: str
    confidence: float
    method: str  # "rule" 或 "semantic"
    query: str


# ============== 核心：热加载函数 ==============
def load_config_if_changed():
    """检查配置文件是否变化，如有变化则重新加载"""
    global intent_examples, rule_mapping, vector_db, model, last_mtime

    # 获取文件修改时间
    try:
        intent_mtime = os.path.getmtime(INTENT_PATH)
        rule_mtime = os.path.getmtime(RULE_PATH)
    except FileNotFoundError as e:
        logger.error(f"配置文件不存在: {e}")
        raise

    # 如果没变化 → 直接返回
    if intent_mtime == last_mtime["intent"] and rule_mtime == last_mtime["rule"]:
        return

    # ==============================================
    # 文件变了！重新加载！（关键！不用重启服务！）
    # ==============================================
    logger.info("=" * 60)
    logger.info("🔄 配置文件已修改，自动重新加载...")
    logger.info("=" * 60)

    last_mtime["intent"] = intent_mtime
    last_mtime["rule"] = rule_mtime

    # 1. 加载意图例句
    with open(INTENT_PATH, "r", encoding="utf-8") as f:
        intent_examples = json.load(f)
    logger.info(f"📂 加载意图示例: {len(intent_examples)} 个代理")

    # 2. 加载规则
    with open(RULE_PATH, "r", encoding="utf-8") as f:
        rule_mapping = json.load(f)
    logger.info(f"📂 加载规则配置: {len(rule_mapping)} 个代理")

    # 3. 第一次才加载模型（后面不再加载）
    if model is None:
        # 优先加载本地模型
        if USE_LOCAL_MODEL and LOCAL_MODEL_DIR.exists():
            logger.info(f"🤖 首次加载本地模型: {LOCAL_MODEL_DIR}")
            model = SentenceTransformer(str(LOCAL_MODEL_DIR))
            logger.info("✅ 本地模型加载完成")
        else:
            logger.info(f"🤖 首次加载在线模型: {MODEL_NAME}")
            model = SentenceTransformer(MODEL_NAME)
            logger.info("✅ 在线模型加载完成")

    # 4. 重新生成向量库（关键！）
    logger.info("🔢 重新生成向量库...")
    vector_db = {}
    total_intents = 0
    
    for agent, intents in intent_examples.items():
        vector_db[agent] = {}
        for intent, examples in intents.items():
            if examples:  # 确保有示例
                emb = model.encode(examples)
                vector_db[agent][intent] = emb.mean(axis=0)
                total_intents += 1
    
    logger.info(f"✅ 重新加载完成！{total_intents} 个意图已更新！")
    logger.info("=" * 60)


# ============== 规则匹配 ==============
def rule_match(query: str) -> Tuple[Optional[str], Optional[str], float]:
    """
    规则匹配
    匹配规则: 检查query是否包含关键词
    """
    if not rule_mapping:
        return None, None, 0.0

    best_match = None
    best_intent = None
    highest_priority = -1

    for agent, intents in rule_mapping.items():
        for intent, config in intents.items():
            keywords = config.get("keywords", [])
            priority = config.get("priority", 0)

            # 检查关键词匹配（不区分大小写）
            if any(keyword.lower() in query.lower() for keyword in keywords):
                # 优先返回高优先级的匹配
                if priority > highest_priority:
                    highest_priority = priority
                    best_match = agent
                    best_intent = intent

    if best_match:
        return best_match, best_intent, 1.0

    return None, None, 0.0


# ============== 语义匹配 ==============
def semantic_match(query: str, threshold: float = SEMANTIC_THRESHOLD) -> Tuple[Optional[str], Optional[str], float]:
    """
    语义匹配
    使用句向量计算相似度
    """
    if not model or not vector_db:
        return None, None, 0.0

    q_vec = model.encode([query])
    max_sim = 0.0
    best_agent = None
    best_intent = None

    for agent, intents in vector_db.items():
        for intent, vec in intents.items():
            sim = cosine_similarity(q_vec, [vec])[0][0]
            if sim > max_sim:
                max_sim = sim
                best_agent = agent
                best_intent = intent

    if max_sim >= threshold:
        return best_agent, best_intent, round(float(max_sim), 4)
    
    return None, None, round(float(max_sim), 4)


# ============== FastAPI 应用 ==============
app = FastAPI(
    title="意图识别智能体",
    description="支持热更新的意图识别服务",
    version="2.1.0-hot"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== API 端点 ==============
@app.get("/")
def root():
    """服务信息"""
    return {
        "service": "意图识别智能体",
        "version": "2.1.0-hot",
        "features": ["规则匹配", "语义匹配", "热更新"],
        "endpoints": {
            "classify": "POST /classify",
            "health": "GET /health",
            "config": "GET /config"
        }
    }


@app.get("/health")
def health_check():
    """健康检查"""
    load_config_if_changed()  # 触发检查
    
    # 判断模型来源
    model_source = "local" if (USE_LOCAL_MODEL and LOCAL_MODEL_DIR.exists()) else "online"
    
    return {
        "status": "healthy",
        "version": "2.1.0-hot",
        "model": MODEL_NAME,
        "model_source": model_source,
        "local_model_path": str(LOCAL_MODEL_DIR) if model_source == "local" else None,
        "threshold": SEMANTIC_THRESHOLD,
        "initialized": model is not None,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


@app.get("/config")
def get_config():
    """获取当前配置"""
    load_config_if_changed()  # 触发检查
    
    # 判断模型来源
    model_source = "local" if (USE_LOCAL_MODEL and LOCAL_MODEL_DIR.exists()) else "online"
    
    return {
        "model": MODEL_NAME,
        "model_source": model_source,
        "local_model_path": str(LOCAL_MODEL_DIR) if model_source == "local" else None,
        "use_local_model": USE_LOCAL_MODEL,
        "local_model_exists": LOCAL_MODEL_DIR.exists(),
        "threshold": SEMANTIC_THRESHOLD,
        "intent_examples": intent_examples,
        "rules": rule_mapping,
        "last_modified": {
            "intent": last_mtime["intent"],
            "rule": last_mtime["rule"]
        }
    }


@app.post("/classify")
def classify(request: QueryRequest):
    """
    意图分类接口
    每次调用前自动检查配置文件是否变化
    """
    start_time = time.time()
    
    # 每次识别前 → 自动检查是否要重新加载
    load_config_if_changed()

    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="查询内容不能为空")

    # 第一步：规则匹配
    agent, intent, confidence = rule_match(query)
    method = "rule"

    # 第二步：语义匹配（规则未命中时）
    if not agent:
        agent, intent, confidence = semantic_match(query)
        method = "semantic"

    processing_time = time.time() - start_time

    if agent:
        return {
            "success": True,
            "result": {
                "agent": agent,
                "intent": intent,
                "confidence": confidence,
                "method": method,
                "query": query,
                "processing_time": processing_time
            }
        }
    else:
        return {
            "success": True,
            "result": {
                "agent": "unknown",
                "intent": "unknown",
                "confidence": confidence,
                "method": method,
                "query": query,
                "explanation": "未匹配到明确的意图",
                "processing_time": processing_time
            }
        }


@app.post("/reload")
def force_reload():
    """强制重新加载配置"""
    global last_mtime
    # 重置时间戳强制重新加载
    last_mtime = {"intent": 0, "rule": 0}
    load_config_if_changed()
    
    return {
        "success": True,
        "message": "配置已强制重新加载",
        "agents": list(intent_examples.keys()) if intent_examples else [],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


@app.post("/process")
async def process_query(request: QueryRequest):
    """
    完整处理流程：意图识别 -> SQL语义理解
    链路：意图识别服务 --> sql-semantics
    """
    import time
    start_time = time.time()
    
    # 第一步：意图识别
    load_config_if_changed()
    query = request.query.strip()
    
    if not query:
        raise HTTPException(status_code=400, detail="查询内容不能为空")
    
    # 意图识别
    agent, intent, confidence = rule_match(query)
    method = "rule"
    
    if not agent:
        agent, intent, confidence = semantic_match(query)
        method = "semantic"
    
    intent_result = {
        "agent": agent or "unknown",
        "intent": intent or "unknown",
        "confidence": confidence,
        "method": method,
        "query": query
    }
    
    logger.info(f"🎯 意图识别完成: {agent}/{intent} ({method})")
    
    # 第二步：调用 SQL语义理解服务
    try:
        async with httpx.AsyncClient() as client:
            semantics_response = await client.post(
                f"{SQL_SEMANTICS_URL}/analyze",
                json={
                    "query": query,
                    "skip_intent": True,
                    "intent_result": intent_result
                },
                timeout=10.0
            )
            
            if semantics_response.status_code == 200:
                semantics_result = semantics_response.json()
                logger.info(f"✅ SQL语义理解完成: success={semantics_result.get('success')}")
            else:
                logger.error(f"❌ SQL语义理解服务错误: {semantics_response.status_code}")
                semantics_result = {
                    "success": False,
                    "error": f"SQL语义理解服务返回错误: {semantics_response.status_code}"
                }
    except Exception as e:
        logger.error(f"❌ 调用SQL语义理解服务失败: {str(e)}")
        semantics_result = {
            "success": False,
            "error": str(e)
        }
    
    processing_time = time.time() - start_time
    
    return {
        "success": True,
        "query": query,
        "intent": intent_result,
        "sql_semantics": semantics_result,
        "processing_time": processing_time
    }


# ============== 启动时先加载一次 ==============
@ app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    logger.info("🚀 服务启动，初始化配置...")
    load_config_if_changed()


# ============== 主函数 ==============
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='意图识别智能体微服务（热更新版）')
    parser.add_argument('--host', type=str, default="0.0.0.0", help='服务监听地址')
    parser.add_argument('--port', type=int, default=8002, help='服务端口')
    parser.add_argument('--threshold', type=float, default=None, help='语义匹配阈值')
    
    args = parser.parse_args()
    
    if args.threshold:
        SEMANTIC_THRESHOLD = args.threshold
    
    print("=" * 70)
    print("🚀 启动意图识别智能体微服务（热更新版）")
    print("=" * 70)
    print(f"📍 服务地址: http://{args.host}:{args.port}")
    print(f"🤖 模型: {MODEL_NAME}")
    print(f"📋 语义匹配阈值: {SEMANTIC_THRESHOLD}")
    print(f"🔄 热更新: 已启用（修改配置文件后自动生效）")
    print(f"📂 配置目录: {CONFIG_DIR}")
    print("=" * 70)
    
    uvicorn.run(app, host=args.host, port=args.port, reload=False, log_level="info")
