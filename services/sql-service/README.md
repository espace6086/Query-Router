# 🗄️ SQL生成智能体微服务

## 📋 服务概述

基于LLM的PostgreSQL SQL语句生成微服务，能够根据自然语言描述智能生成符合PostgreSQL规范的SQL语句。

### 🚀 快速启动

#### 方式1: 直接运行
```bash
python main.py
```

#### 方式2: 命令行参数
```bash
python main.py --host 0.0.0.0 --port 8004 --model qwen3:8b --timeout 30
```

#### 方式3: Docker部署
```bash
# 构建镜像
docker build -t sql-service .

# 运行容器
docker run -p 8004:8004 sql-service
```

#### 方式4: Docker Compose
```bash
docker-compose up -d
```

### 🌍 环境变量配置

```bash
# 服务配置
SQL_HOST=0.0.0.0
SQL_PORT=8004

# Ollama配置
OLLAMA_BASE_URL=localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT=30
OLLAMA_MAX_TOKENS=500
OLLAMA_TEMPERATURE=0.1
OLLAMA_TOP_P=0.9

# SQL配置
SQL_CONFIG_PATH=sql_config.json
```

### 📚 API接口

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| GET | `/schema` | 数据库表结构 |
| GET | `/rules` | SQL生成规则 |
| POST | `/generate` | 生成SQL语句 |
| POST | `/validate` | 验证SQL语句 |
| POST | `/reload` | 重新加载配置 |

### 🔧 SQL生成示例

#### 简单查询
```bash
curl -X POST http://localhost:8004/generate \
  -H 'Content-Type: application/json' \
  -d '{"query":"查询所有用户"}'
```

#### 条件查询
```bash
curl -X POST http://localhost:8004/generate \
  -H 'Content-Type: application/json' \
  -d '{"query":"查询年龄大于25岁的用户"}'
```

#### 连接查询
```bash
curl -X POST http://localhost:8004/generate \
  -H 'Content-Type: application/json' \
  -d '{"query":"查询用户张三的所有订单"}'
```

#### 聚合查询
```bash
curl -X POST http://localhost:8004/generate \
  -H 'Content-Type: application/json' \
  -d '{"query":"统计每个产品的总销量"}'
```

### 📁 目录结构

```
sql-service/
├── main.py                    # 服务启动入口
├── sql_generator_server.py    # SQL生成服务器
├── quick_test_sql.py         # 快速测试脚本
├── test_parameterized_config.py # 参数化配置测试
├── sql_config.json           # SQL配置文件
├── requirements.txt          # Python依赖
├── Dockerfile               # Docker镜像构建
├── docker-compose.yml       # Docker Compose配置
└── README.md                # 服务文档
```

### 🗄️ 数据库表结构

服务预配置了以下表结构：

1. **users** - 用户信息表
2. **products** - 产品信息表
3. **orders** - 订单信息表
4. **categories** - 产品分类表
5. **order_items** - 订单明细表

#### 查看表结构
```bash
curl -X GET http://localhost:8004/schema
```

### 🔍 SQL验证

#### 验证SQL语句
```bash
curl -X POST http://localhost:8004/validate \
  -H 'Content-Type: application/json' \
  -d '{"sql":"SELECT id, name FROM users WHERE age > 18"}'
```

#### 验证结果示例
```json
{
  "success": true,
  "validation": {
    "valid": true,
    "errors": [],
    "warnings": [],
    "postgresql_syntax": false
  }
}
```

### 🧪 测试

#### 快速测试
```bash
python quick_test_sql.py
```

#### 参数化配置测试
```bash
python test_parameterized_config.py
```

#### 健康检查
```bash
curl -X GET http://localhost:8004/health
```

### 🎯 支持的SQL类型

- **SELECT** - 查询语句
- **INSERT** - 插入语句
- **UPDATE** - 更新语句
- **DELETE** - 删除语句
- **CREATE** - 建表语句
- **ALTER** - 修改表结构
- **JOIN** - 连接查询
- **GROUP BY** - 分组查询
- **ORDER BY** - 排序查询

### 📊 监控

#### 健康检查端点
```json
{
  "status": "healthy",
  "ollama_connected": true,
  "model": "qwen3:8b",
  "version": "1.0.0",
  "timestamp": "2026-04-03 00:20:00"
}
```

#### 服务信息端点
```json
{
  "service": "SQL生成智能体微服务",
  "version": "1.0.0",
  "status": "running",
  "model": "qwen3:8b",
  "description": "基于LLM的PostgreSQL SQL语句生成服务",
  "database": "PostgreSQL"
}
```

### 🔄 配置管理

#### 查看当前配置
```bash
curl -X GET http://localhost:8004/schema
```

#### 重新加载配置
```bash
curl -X POST http://localhost:8004/reload
```

#### 修改表结构
1. 编辑 `sql_config.json` 文件
2. 调用 `/reload` 接口
3. 新配置立即生效

### 🐛 故障排除

#### 常见问题

1. **Ollama连接失败**
   - 检查Ollama服务是否运行
   - 验证 `OLLAMA_BASE_URL` 配置

2. **SQL生成超时**
   - 增加 `OLLAMA_TIMEOUT` 值
   - 减少 `OLLAMA_MAX_TOKENS` 值

3. **配置文件错误**
   - 检查 `sql_config.json` 格式
   - 查看服务日志获取详细错误信息

4. **端口冲突**
   - 修改 `SQL_PORT` 环境变量
   - 检查端口是否被其他服务占用

### 🚀 部署建议

#### 开发环境
```bash
# 使用默认配置
python main.py
```

#### 测试环境
```bash
# 使用环境变量
export SQL_PORT=8004
export OLLAMA_TIMEOUT=15
python main.py
```

#### 生产环境
```bash
# 使用命令行参数
python main.py \
  --host 0.0.0.0 \
  --port 8004 \
  --ollama-url production-ollama:11434 \
  --model qwen3:8b \
  --timeout 60 \
  --max-tokens 1000
```

#### 容器化部署
```bash
# 使用Docker Compose
docker-compose -f docker-compose.yml up -d

# 查看日志
docker-compose logs -f sql-service
```

### 📈 性能优化

#### 调优参数
- `OLLAMA_TIMEOUT` - 根据网络环境调整
- `OLLAMA_MAX_TOKENS` - 根据SQL复杂度调整
- `OLLAMA_TEMPERATURE` - 降低以提高准确性
- `OLLAMA_TOP_P` - 调整以平衡创造性和准确性

#### 建议配置
```bash
# 高准确性配置
OLLAMA_TEMPERATURE=0.1
OLLAMA_TOP_P=0.9
OLLAMA_MAX_TOKENS=500

# 快速响应配置
OLLAMA_TIMEOUT=15
OLLAMA_MAX_TOKENS=300
```

### 📞 支持

如有问题，请查看：
1. 服务日志
2. 健康检查端点
3. 配置文件格式
4. Ollama服务状态