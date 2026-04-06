# ⚡ SQL执行微服务文档

## 📋 服务概述

SQL执行微服务是Query-Router系统中的核心执行组件，负责接收来自SQL生成服务的SQL语句，在PostgreSQL数据库中安全执行，并返回结构化的执行结果。

### 🎯 核心职责

- **SQL执行**: 接收并执行SQL语句
- **连接管理**: 维护数据库连接池
- **安全验证**: SQL语句安全性检查
- **结果处理**: 结构化执行结果返回
- **批量执行**: 支持多条SQL批量执行

## 🏗️ 技术架构

### 架构组件

```mermaid
graph TB
    subgraph "SQL执行微服务"
        A[HTTP服务器] --> B[SQL执行器]
        B --> C[连接池管理器]
        C --> D[PostgreSQL数据库]
        B --> E[SQL验证器]
        B --> F[结果处理器]
    end
    
    subgraph "输入输出"
        G[SQL生成服务] --> A
        A --> H[执行结果]
    end
```

### 核心模块

#### 1. SQLExecutor (SQL执行器)
- **连接池管理**: 维护5个数据库连接
- **SQL执行**: 支持SELECT、INSERT、UPDATE、DELETE、DDL
- **事务管理**: 自动提交和回滚
- **错误处理**: 详细的错误信息返回

#### 2. SQLExecutionHandler (HTTP处理器)
- **请求解析**: JSON请求体解析
- **参数验证**: SQL语句和参数验证
- **响应格式化**: JSON响应格式化
- **CORS支持**: 跨域请求支持

#### 3. 安全验证器
- **危险操作检测**: 禁止DROP DATABASE等
- **SQL注入防护**: 检测UNION等风险
- **参数化查询**: 支持安全参数传递

## 📚 API接口文档

### 基础信息

- **服务地址**: `http://localhost:8006`
- **内容类型**: `application/json`
- **字符编码**: `UTF-8`

### 接口列表

| 方法 | 路径 | 功能 | 状态码 |
|------|------|------|--------|
| GET | `/` | 服务信息 | 200 |
| GET | `/health` | 健康检查 | 200 |
| GET | `/database/info` | 数据库信息 | 200 |
| GET | `/database/tables` | 表结构信息 | 200 |
| POST | `/execute` | 执行SQL | 200 |
| POST | `/execute/batch` | 批量执行 | 200 |

### 接口详情

#### 1. 服务信息
```http
GET /
```

**响应示例**:
```json
{
  "service": "SQL执行微服务",
  "version": "1.0.0",
  "status": "running",
  "description": "PostgreSQL SQL语句执行服务",
  "database": "PostgreSQL"
}
```

#### 2. 健康检查
```http
GET /health
```

**响应示例**:
```json
{
  "status": "healthy",
  "database_connected": true,
  "database": "postgres",
  "available_connections": 5,
  "timestamp": "2026-04-03 00:00:00"
}
```

#### 3. 数据库信息
```http
GET /database/info
```

**响应示例**:
```json
{
  "success": true,
  "database": "postgres",
  "host": "localhost",
  "port": 5432,
  "version": "PostgreSQL 15.0",
  "size": "32 MB",
  "active_connections": 3,
  "pool_size": 5,
  "available_connections": 5
}
```

#### 4. 表结构信息
```http
GET /database/tables
```

**响应示例**:
```json
{
  "success": true,
  "tables": [
    {
      "table_name": "users",
      "table_type": "BASE TABLE",
      "row_count": 3,
      "columns": [
        {
          "column_name": "id",
          "data_type": "integer",
          "is_nullable": "NO",
          "column_default": "nextval('users_id_seq'::regclass)"
        },
        {
          "column_name": "username",
          "data_type": "character varying",
          "is_nullable": "NO",
          "column_default": null
        }
      ]
    }
  ],
  "total_tables": 3
}
```

#### 5. 执行SQL
```http
POST /execute
Content-Type: application/json

{
  "sql": "SELECT * FROM users WHERE age > %s",
  "params": [25]
}
```

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "id": 2,
      "username": "bob",
      "email": "bob@example.com",
      "age": 30,
      "created_at": "2026-04-03 00:00:00",
      "updated_at": "2026-04-03 00:00:00"
    }
  ],
  "columns": ["id", "username", "email", "age", "created_at", "updated_at"],
  "row_count": 1,
  "sql_type": "SELECT",
  "execution_time": 0.015
}
```

#### 6. 批量执行
```http
POST /execute/batch
Content-Type: application/json

{
  "queries": [
    {
      "sql": "INSERT INTO users (username, email, age) VALUES (%s, %s, %s)",
      "params": ["dave", "dave@example.com", 28]
    },
    {
      "sql": "SELECT COUNT(*) as total FROM users"
    }
  ]
}
```

**响应示例**:
```json
{
  "success": true,
  "results": [
    {
      "index": 0,
      "success": true,
      "affected_rows": 1,
      "sql_type": "INSERT",
      "execution_time": 0.012
    },
    {
      "index": 1,
      "success": true,
      "data": [{"total": 4}],
      "row_count": 1,
      "sql_type": "SELECT",
      "execution_time": 0.008
    }
  ],
  "total_queries": 2,
  "successful_queries": 2
}
```

## ⚙️ 配置管理

### 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `SQL_EXEC_HOST` | `0.0.0.0` | 服务监听地址 |
| `SQL_EXEC_PORT` | `8006` | 服务端口 |
| `DB_HOST` | `localhost` | 数据库主机 |
| `DB_PORT` | `5432` | 数据库端口 |
| `DB_NAME` | `postgres` | 数据库名称 |
| `DB_USER` | `postgres` | 数据库用户 |
| `DB_PASSWORD` | `postgres` | 数据库密码 |
| `DB_SSLMODE` | `prefer` | SSL连接模式 |
| `DB_CONNECT_TIMEOUT` | `10` | 连接超时时间（秒） |

### 命令行参数

```bash
python main.py --help

选项:
  --host HOST           服务监听地址
  --port PORT           服务端口
  --db-host DB_HOST     数据库主机
  --db-port DB_PORT     数据库端口
  --db-name DB_NAME     数据库名称
  --db-user DB_USER     数据库用户
  --db-password DB_PASSWORD 数据库密码
  --db-sslmode DB_SSLMODE 数据库SSL模式
  --db-timeout DB_TIMEOUT 数据库连接超时
```

## 🔧 功能特性

### 连接池管理

```python
# 连接池配置
pool_size = 5  # 连接池大小
connect_timeout = 10  # 连接超时
application_name = 'sql-execution-service'  # 应用标识
```

**特性**:
- 自动连接创建和回收
- 连接有效性检查
- 连接泄漏防护
- 性能监控

### SQL安全验证

```python
# 危险操作检测
dangerous_patterns = [
    'DROP DATABASE',
    'DROP SCHEMA', 
    'TRUNCATE'
]

# 允许但警告的操作
warning_patterns = [
    'DELETE FROM',
    'UPDATE'
]
```

**安全措施**:
- 禁止危险操作
- SQL注入风险检测
- 参数化查询支持
- 执行权限控制

### 执行结果处理

**SELECT查询**:
```json
{
  "success": true,
  "data": [...],
  "columns": [...],
  "row_count": 10,
  "sql_type": "SELECT",
  "execution_time": 0.015
}
```

**INSERT/UPDATE/DELETE**:
```json
{
  "success": true,
  "affected_rows": 1,
  "sql_type": "INSERT",
  "execution_time": 0.012
}
```

**DDL语句**:
```json
{
  "success": true,
  "sql_type": "DDL",
  "message": "DDL语句执行成功",
  "execution_time": 0.025
}
```

## 🚀 部署指南

### 开发环境

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py

# 自定义配置
python main.py --host 0.0.0.0 --port 8006 --db-host localhost
```

### Docker部署

```bash
# 构建镜像
docker build -t sql-execution-service .

# 运行容器
docker run -p 8006:8006 \
  -e DB_HOST=localhost \
  -e DB_PORT=5432 \
  -e DB_NAME=postgres \
  -e DB_USER=postgres \
  -e DB_PASSWORD=postgres \
  sql-execution-service
```

### Docker Compose部署

```bash
# 启动服务（包含PostgreSQL）
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 生产环境配置

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  sql-execution-service:
    image: sql-execution-service:latest
    environment:
      - SQL_EXEC_HOST=0.0.0.0
      - SQL_EXEC_PORT=8006
      - DB_HOST=postgres-prod
      - DB_PORT=5432
      - DB_NAME=production_db
      - DB_USER=app_user
      - DB_PASSWORD=${DB_PASSWORD}
      - DB_SSLMODE=require
    deploy:
      replicas: 3
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
```

## 🧪 测试指南

### 单元测试

```bash
# 运行测试脚本
python test_sql_executor.py

# 指定测试类型
python test_sql_executor.py --test health
python test_sql_executor.py --test query
python test_sql_executor.py --test batch
```

### 集成测试

```bash
# 测试服务启动
curl -X GET http://localhost:8006/health

# 测试SQL执行
curl -X POST http://localhost:8006/execute \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT 1 as test"}'

# 测试批量执行
curl -X POST http://localhost:8006/execute/batch \
  -H 'Content-Type: application/json' \
  -d '{"queries": [{"sql": "SELECT 1"}, {"sql": "SELECT 2"}]}'
```

### 性能测试

```bash
# 并发测试
for i in {1..10}; do
  curl -X POST http://localhost:8006/execute \
    -H 'Content-Type: application/json' \
    -d '{"sql": "SELECT pg_sleep(0.1)"}' &
done
wait
```

## 📊 监控和日志

### 健康检查

```bash
# 服务健康状态
curl -X GET http://localhost:8006/health

# 数据库连接状态
curl -X GET http://localhost:8006/database/info
```

### 性能指标

- **执行时间**: 每个SQL的执行时间
- **连接池状态**: 可用连接数
- **错误率**: 失败请求统计
- **并发数**: 同时处理的请求数

### 日志格式

```
[2026-04-03 00:00:00] "GET /health HTTP/1.1" 200 -
[2026-04-03 00:00:01] "POST /execute HTTP/1.1" 200 -
[2026-04-03 00:00:02] "POST /execute/batch HTTP/1.1" 200 -
```

## 🛡️ 安全考虑

### SQL注入防护

```python
# ✅ 安全：参数化查询
sql = "SELECT * FROM users WHERE id = %s"
params = [user_id]

# ❌ 危险：字符串拼接
sql = f"SELECT * FROM users WHERE id = {user_id}"
```

### 权限控制

```sql
-- 最小权限原则
GRANT SELECT, INSERT, UPDATE, DELETE ON app_tables TO app_user;
GRANT USAGE ON SEQUENCES TO app_user;
-- 不授予DROP、ALTER等危险权限
```

### 网络安全

```yaml
# 生产环境网络配置
networks:
  sql-network:
    driver: bridge
    internal: true  # 内部网络，不暴露到外网
```

## 🔧 故障排除

### 常见问题

#### 1. 数据库连接失败
```bash
# 检查数据库配置
curl -X GET http://localhost:8006/database/info

# 检查网络连接
telnet localhost 5432

# 检查数据库状态
docker-compose logs postgres
```

#### 2. SQL执行错误
```bash
# 检查SQL语法
curl -X POST http://localhost:8006/execute \
  -H 'Content-Type: application/json' \
  -d '{"sql": "EXPLAIN SELECT * FROM users"}'

# 检查表结构
curl -X GET http://localhost:8006/database/tables
```

#### 3. 性能问题
```bash
# 检查连接池状态
curl -X GET http://localhost:8006/health

# 监控执行时间
curl -X POST http://localhost:8006/execute \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT COUNT(*) FROM users"}'
```

### 调试模式

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 查看SQL执行计划
cursor.execute("EXPLAIN ANALYZE SELECT * FROM users")
```

## 📈 性能优化

### 连接池优化

```python
# 根据并发需求调整连接池大小
pool_size = min(20, max(5, cpu_count() * 2))

# 连接超时设置
connect_timeout = 10
statement_timeout = 30000  # 30秒
```

### SQL优化

```sql
-- 添加索引
CREATE INDEX idx_users_email ON users(email);

-- 使用EXPLAIN分析
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com';
```

### 缓存策略

```python
# 查询结果缓存（可选）
from functools import lru_cache

@lru_cache(maxsize=100)
def get_table_info(table_name):
    # 缓存表结构信息
    pass
```

## 🔄 版本更新

### v1.0.0 特性
- ✅ 基础SQL执行功能
- ✅ 连接池管理
- ✅ 安全