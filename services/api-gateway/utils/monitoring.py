"""
监控客户端 - 向 monitoring-service 上报追踪数据
"""

import time
import uuid
from typing import Dict, Any, Optional
from datetime import datetime
import httpx
from app.config import get_settings


class MonitoringClient:
    """监控客户端"""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.monitoring_service_url
        self.enabled = bool(self.base_url)
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=5.0)
        return self._client
    
    async def report_span(
        self,
        service: str,
        operation: str,
        start_time: float,
        end_time: float,
        status: str = "ok",
        trace_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        tags: Optional[Dict[str, Any]] = None
    ) -> bool:
        """上报追踪跨度"""
        if not self.enabled:
            return False
        
        try:
            span_id = str(uuid.uuid4())[:16]
            trace_id = trace_id or str(uuid.uuid4())
            
            span_data = {
                "trace_id": trace_id,
                "span_id": span_id,
                "parent_id": parent_id,
                "service": service,
                "operation": operation,
                "start_time": start_time,
                "end_time": end_time,
                "duration_ms": (end_time - start_time) * 1000,
                "status": status,
                "tags": tags or {}
            }
            
            client = await self._get_client()
            response = await client.post(
                f"{self.base_url}/api/v1/spans",
                json=span_data
            )
            return response.status_code == 200
        except Exception:
            # 监控上报失败不应影响主业务
            return False
    
    async def report_metric(
        self,
        service: str,
        metric_type: str,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None
    ) -> bool:
        """上报指标"""
        if not self.enabled:
            return False
        
        try:
            metric_data = {
                "timestamp": time.time(),
                "service": service,
                "metric_type": metric_type,
                "name": name,
                "value": value,
                "labels": labels or {}
            }
            
            client = await self._get_client()
            response = await client.post(
                f"{self.base_url}/api/v1/metrics",
                json=metric_data
            )
            return response.status_code == 200
        except Exception:
            return False
    
    async def report_log(
        self,
        level: str,
        service: str,
        message: str,
        trace_id: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None
    ) -> bool:
        """上报日志"""
        if not self.enabled:
            return False
        
        try:
            log_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": level,
                "service": service,
                "message": message,
                "trace_id": trace_id,
                "extra": extra or {}
            }
            
            client = await self._get_client()
            response = await client.post(
                f"{self.base_url}/api/v1/logs",
                json=log_data
            )
            return response.status_code == 200
        except Exception:
            return False
    
    async def close(self):
        """关闭客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None


# 全局监控客户端实例
monitoring_client = MonitoringClient()
