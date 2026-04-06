#!/usr/bin/env python3
"""测试 monitoring-service 数据上报和查询"""

import requests
import time
import json
from datetime import datetime

MONITORING_URL = "http://localhost:8008"

def test_health():
    """测试健康检查"""
    print("=== 1. 健康检查 ===")
    resp = requests.get(f"{MONITORING_URL}/health")
    print(json.dumps(resp.json(), indent=2))
    print()

def test_report_spans():
    """上报追踪数据"""
    print("=== 2. 上报追踪数据 ===")
    
    services = ["api-gateway", "sql-generator", "intent-service", "sql-query"]
    operations = ["proxy_request", "generate_sql", "classify_intent", "execute_query"]
    
    for i in range(10):
        service = services[i % len(services)]
        operation = operations[i % len(operations)]
        start_time = time.time() - 2
        end_time = time.time()
        
        span = {
            "trace_id": f"trace-{int(time.time())}-{i}",
            "span_id": f"span-{i}",
            "service": service,
            "operation": operation,
            "start_time": start_time,
            "end_time": end_time,
            "status": "ok" if i % 3 != 0 else "error",
            "tags": {
                "path": f"/api/v1/{service}/execute",
                "method": "POST",
                "duration_ms": (end_time - start_time) * 1000
            }
        }
        
        resp = requests.post(f"{MONITORING_URL}/api/v1/spans", json=span)
        print(f"  Span {i}: {resp.json()}")
    
    print()

def test_report_metrics():
    """上报指标数据"""
    print("=== 3. 上报指标数据 ===")
    
    services = ["api-gateway", "sql-generator", "intent-service"]
    
    for service in services:
        # 请求计数
        metric = {
            "timestamp": time.time(),
            "service": service,
            "metric_type": "counter",
            "name": "requests",
            "value": 100 + hash(service) % 50,
            "labels": {"endpoint": "/api/v1/execute"}
        }
        resp = requests.post(f"{MONITORING_URL}/api/v1/metrics", json=metric)
        print(f"  {service} requests: {resp.json()}")
        
        # 错误计数
        metric["name"] = "errors"
        metric["value"] = hash(service) % 10
        resp = requests.post(f"{MONITORING_URL}/api/v1/metrics", json=metric)
        print(f"  {service} errors: {resp.json()}")
        
        # 延迟直方图
        metric["metric_type"] = "histogram"
        metric["name"] = "duration"
        metric["value"] = 100 + hash(service) % 200
        resp = requests.post(f"{MONITORING_URL}/api/v1/metrics", json=metric)
        print(f"  {service} duration: {resp.json()}")
    
    print()

def test_report_logs():
    """上报日志"""
    print("=== 4. 上报日志 ===")
    
    logs = [
        {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "INFO",
            "service": "api-gateway",
            "message": "Request processed successfully",
            "trace_id": f"trace-{int(time.time())}",
            "extra": {"duration_ms": 150, "status_code": 200}
        },
        {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "WARNING",
            "service": "sql-generator",
            "message": "High latency detected",
            "extra": {"duration_ms": 2500, "threshold": 2000}
        },
        {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "ERROR",
            "service": "intent-service",
            "message": "Failed to classify intent",
            "trace_id": f"trace-{int(time.time())}-error",
            "extra": {"error": "Model timeout", "query": "查询数据"}
        }
    ]
    
    for log in logs:
        resp = requests.post(f"{MONITORING_URL}/api/v1/logs", json=log)
        print(f"  Log: {resp.json()}")
    
    print()

def test_query_data():
    """查询数据"""
    print("=== 5. 查询追踪数据 ===")
    resp = requests.get(f"{MONITORING_URL}/api/v1/traces?limit=5")
    data = resp.json()
    print(f"  总追踪数: {data['total']}")
    for trace in data['traces'][:3]:
        print(f"  - Trace: {trace['trace_id']}, Status: {trace['status']}, Spans: {len(trace['spans'])}")
    
    print("\n=== 6. 查询指标数据 ===")
    resp = requests.get(f"{MONITORING_URL}/api/v1/metrics")
    data = resp.json()
    print(f"  总指标数: {data['total']}")
    for metric in data['metrics'][:5]:
        print(f"  - {metric['service']}/{metric['name']}: {metric['value']}")
    
    print("\n=== 7. 查询日志 ===")
    resp = requests.get(f"{MONITORING_URL}/api/v1/logs?limit=5")
    data = resp.json()
    print(f"  总日志数: {data['total']}")
    for log in data['logs'][:3]:
        print(f"  - [{log['level']}] {log['service']}: {log['message'][:50]}")
    
    print("\n=== 8. 服务统计 ===")
    resp = requests.get(f"{MONITORING_URL}/api/v1/stats")
    print(json.dumps(resp.json(), indent=2))

if __name__ == "__main__":
    test_health()
    test_report_spans()
    test_report_metrics()
    test_report_logs()
    test_query_data()
    
    print("\n✅ 所有测试完成！访问 http://localhost:8008/dashboard 查看可视化面板")
