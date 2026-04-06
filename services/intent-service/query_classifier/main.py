from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import time
from datetime import datetime
from typing import Optional

from .models import QueryRequest, QueryResponse, HealthResponse
from .classifier import create_classifier
from .config import Settings
from .intent_config import intent_config


# 全局分类器实例
classifier = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global classifier
    
    # 启动时初始化
    settings = Settings()
    
    try:
        # 创建分类器实例
        provider_type = os.getenv("LLM_PROVIDER", "mock")
        
        if provider_type == "openai":
            classifier = create_classifier(
                provider_type="openai",
                api_key=settings.openai_api_key,
                model=settings.openai_model
            )
        elif provider_type == "ollama":
            classifier = create_classifier(
                provider_type="ollama",
                base_url=settings.ollama_base_url,
                model=settings.ollama_model
            )
        else:
            classifier = create_classifier(provider_type="mock")
        
        # 健康检查
        if await classifier.health_check():
            print("✅ Query分类器服务启动成功")
        else:
            print("⚠️ Query分类器服务启动但健康检查失败")
            
    except Exception as e:
        print(f"❌ Query分类器服务启动失败: {str(e)}")
        raise
    
    yield
    
    # 关闭时清理
    print("🔄 Query分类器服务正在关闭...")


# 创建FastAPI应用
app = FastAPI(
    title="Query分类器微服务",
    description="基于LLM大语言模型的Query意图识别服务",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_classifier():
    """获取分类器实例"""
    if classifier is None:
        raise HTTPException(status_code=503, detail="分类器服务未初始化")
    return classifier


@app.get("/", response_model=dict)
async def root():
    """根路径"""
    return {
        "service": "Query分类器微服务",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    try:
        classifier_instance = get_classifier()
        is_healthy = await classifier_instance.health_check()
        
        return HealthResponse(
            status="healthy" if is_healthy else "unhealthy",
            version="1.0.0",
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        return HealthResponse(
            status="error",
            version="1.0.0",
            timestamp=datetime.now().isoformat()
        )


@app.post("/classify", response_model=QueryResponse)
async def classify_query(
    request: QueryRequest,
    classifier_instance = Depends(get_classifier)
):
    """
    意图分类接口
    
    Args:
        request: 查询请求
        classifier_instance: 分类器实例
        
    Returns:
        QueryResponse: 分类结果
    """
    try:
        result = await classifier_instance.classify(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分类失败: {str(e)}")


@app.get("/intents")
async def get_supported_intents():
    """获取支持的意图类型"""
    return {
        "intents": intent_config.get_api_response_format(),
        "config_version": intent_config._config.get("version", "1.0"),
        "total_count": len(intent_config.get_intents())
    }


@app.get("/stats")
async def get_service_stats():
    """获取服务统计信息"""
    return {
        "service": "Query分类器",
        "uptime": "运行中",
        "version": "1.0.0",
        "config_version": intent_config._config.get("version", "1.0"),
        "intent_count": len(intent_config.get_intents()),
        "endpoints": [
            {"path": "/", "method": "GET", "description": "服务信息"},
            {"path": "/health", "method": "GET", "description": "健康检查"},
            {"path": "/classify", "method": "POST", "description": "意图分类"},
            {"path": "/intents", "method": "GET", "description": "支持的意图类型"},
            {"path": "/intents/reload", "method": "POST", "description": "重新加载配置"},
            {"path": "/stats", "method": "GET", "description": "服务统计"}
        ]
    }


@app.post("/intents/reload")
async def reload_intent_config():
    """重新加载意图配置"""
    try:
        intent_config.reload_config()
        return {
            "success": True,
            "message": "意图配置重新加载成功",
            "config_version": intent_config._config.get("version", "1.0"),
            "intent_count": len(intent_config.get_intents())
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重新加载配置失败: {str(e)}")


@app.post("/intents/{intent_name}")
async def add_intent(intent_name: str, description: str, examples: List[str] = [], keywords: List[str] = []):
    """添加新意图"""
    try:
        intent_config.add_intent(intent_name, description, examples, keywords)
        return {
            "success": True,
            "message": f"意图 '{intent_name}' 添加成功",
            "intent": intent_config.get_intent_info(intent_name)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加意图失败: {str(e)}")


@app.put("/intents/{intent_name}")
async def update_intent(intent_name: str, description: str = None, examples: List[str] = None, keywords: List[str] = None):
    """更新意图配置"""
    try:
        update_data = {}
        if description is not None:
            update_data["description"] = description
        if examples is not None:
            update_data["examples"] = examples
        if keywords is not None:
            update_data["keywords"] = keywords
        
        intent_config.update_intent(intent_name, **update_data)
        return {
            "success": True,
            "message": f"意图 '{intent_name}' 更新成功",
            "intent": intent_config.get_intent_info(intent_name)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新意图失败: {str(e)}")


@app.delete("/intents/{intent_name}")
async def remove_intent(intent_name: str):
    """删除意图"""
    try:
        if intent_name == intent_config.get_default_intent():
            raise HTTPException(status_code=400, detail="不能删除默认意图")
        
        intent_config.remove_intent(intent_name)
        return {
            "success": True,
            "message": f"意图 '{intent_name}' 删除成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除意图失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    
    settings = Settings()
    uvicorn.run(
        "query_classifier.main:app",
        host=settings.service_host,
        port=settings.service_port,
        reload=True
    )