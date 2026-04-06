# 本地模型目录

此目录用于存放意图识别服务的本地模型文件。

## 当前模型

- **模型名称**: paraphrase-multilingual-MiniLM-L12-v2
- **模型类型**: 多语言句向量模型
- **模型大小**: 约 470MB
- **用途**: 语义匹配意图识别

## 模型加载优先级

服务启动时会按以下优先级加载模型：

1. **本地模型** (优先)
   - 路径: `./models/paraphrase-multilingual-MiniLM-L12-v2/`
   - 需要设置环境变量: `USE_LOCAL_MODEL=true` (默认)

2. **在线模型** (备用)
   - 从 HuggingFace 自动下载
   - 模型名称: `paraphrase-multilingual-MiniLM-L12-v2`

## 环境变量配置

```bash
# 使用本地模型（默认）
export USE_LOCAL_MODEL=true

# 使用在线模型
export USE_LOCAL_MODEL=false

# 指定模型名称（在线模式时使用）
export INTENT_MODEL=paraphrase-multilingual-MiniLM-L12-v2
```

## 模型文件说明

```
models/
└── paraphrase-multilingual-MiniLM-L12-v2/
    ├── config.json                    # 模型配置
    ├── model.safetensors              # 模型权重 (470MB)
    ├── tokenizer.json                 # 分词器
    ├── tokenizer_config.json          # 分词器配置
    ├── config_sentence_transformers.json  # SentenceTransformer 配置
    ├── modules.json                   # 模块配置
    ├── sentence_bert_config.json      # SBERT 配置
    ├── special_tokens_map.json        # 特殊 token 映射
    ├── README.md                      # 模型说明
    └── 1_Pooling/
        └── config.json                # Pooling 层配置
```

## 切换模型

如需使用其他模型：

1. 将新模型文件放入 `models/` 目录
2. 修改代码中的 `LOCAL_MODEL_DIR` 路径
3. 重启服务

## 查看模型信息

访问健康检查接口查看当前使用的模型来源：

```bash
curl http://localhost:8002/health
```

响应示例：
```json
{
  "status": "healthy",
  "model": "paraphrase-multilingual-MiniLM-L12-v2",
  "model_source": "local",
  "local_model_path": "/path/to/models/paraphrase-multilingual-MiniLM-L12-v2"
}
```
