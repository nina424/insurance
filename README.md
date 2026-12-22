# 安心保 · 保险商城与 AI 智能顾问

一个基于 FastAPI、LangGraph、PostgreSQL、Milvus 和 React 的保险商城演示项目。项目包含保险产品展示、AI 智能顾问、产品推荐、理赔服务、人工转接、闲聊以及条款引用溯源等功能。

## 功能特性

- 保险产品列表和产品详情
- 多会话 AI 智能顾问
- LangGraph 意图路由，支持：
  - 闲聊 `chitchat`
  - 产品推荐与方案管理 `recommendation_plan`
  - 理赔服务 `claim`
  - 人工转接 `human_handoff`
  - 兜底理解 `fallback`
- 产品条款 RAG 检索
- SSE 流式回答
- 条款引用溯源：
  - 回答中显示可点击的引用编号
  - 消息末尾显示“引用来源”
  - 点击引用打开右侧“条款引用”抽屉
  - 同一份条款 PDF 只显示一次
- 理赔记录和保单查询
- 保险方案保存
- 演示登录

## 技术栈

### 后端

- Python 3.14+
- FastAPI
- LangGraph / LangChain
- DeepSeek
- PostgreSQL
- SQLAlchemy / asyncpg
- Milvus
- LangChain Milvus
- Ollama Embedding
- DashScope Rerank
- MinerU

### 前端

- React
- TypeScript
- Vite
- Ant Design

### 基础设施

- Docker Compose
- PostgreSQL 16
- etcd
- MinIO
- Milvus
- Attu

## 项目结构

```text
insurance/
├── agent-service/            # FastAPI + LangGraph 后端
│   ├── app/
│   │   ├── agents/           # 意图路由和各类 Agent
│   │   ├── modules/          # 产品、会话、理赔方案等业务模块
│   │   ├── rag/              # RAG 检索、知识库切分和入库
│   │   └── main.py
│   ├── scripts/
│   │   └── ingest_rag.py     # 条款知识库入库脚本
│   ├── data/raw/             # 本地原始 PDF，已被 Git 忽略
│   ├── pyproject.toml
│   └── .env.example
├── frontend/                 # React 前端
│   ├── src/
│   └── README.md
├── deploy/
│   ├── docker-compose.yml
│   ├── .env.example
│   ├── postgres/             # 数据库初始化 SQL
│   └── milvus/               # Milvus user.yaml
├── check.py                  # 数据库连接检查脚本
├── .gitignore
└── README.md
```

## 本地启动

> 以下命令默认在项目根目录执行。若终端当前位于子目录，请先返回项目根目录。

### 1. 环境要求

- Windows PowerShell
- Docker Desktop
- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- Node.js 18+（推荐 20+）
- Ollama

### 2. 准备环境变量

#### 后端环境

复制配置示例：

```powershell
cd agent-service
Copy-Item .env.example .env
```

修改 `.env`，至少需要：

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=insurance
DB_USER=insurance
DB_PASSWORD=<与 deploy/.env 中 POSTGRES_PASSWORD 一致>

DEEPSEEK_API_KEY=<你的 DeepSeek API Key>
MINERU_TOKEN=<你的 MinerU Token>
DASHSCOPE_API_KEY=<你的 DashScope API Key>
CHAT_MODEL=deepseek-v4-flash
```

> API Key 也可以放在 Windows 环境变量中，SQL 配置和模型配置仍应从 `.env` 或系统环境变量读取。不要提交真实 Key。

#### Docker 数据层环境

```powershell
cd deploy
Copy-Item .env.example .env
```

修改 `deploy/.env`：

```dotenv
POSTGRES_DB=insurance
POSTGRES_USER=insurance
POSTGRES_PASSWORD=<数据库密码>
POSTGRES_PORT=5432

MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=<MinIO 密码>
MINIO_API_PORT=9000
MINIO_CONSOLE_PORT=9001

MILVUS_PORT=19530
```

#### Milvus Rerank 配置

```powershell
cd deploy\milvus
Copy-Item user.yaml.example user.yaml
```

在 `user.yaml` 中填入 DashScope Key。该文件包含真实凭据，已被 `.gitignore` 忽略。

### 3. 启动数据服务

在 `deploy` 目录执行：

```powershell
cd deploy
docker compose up -d
```

启动后包含：

| 容器 | 作用 | 端口 |
|---|---|---|
| `postgres` | PostgreSQL 业务库和 LangGraph Checkpointer | `5432` |
| `etcd` | Milvus 元数据存储 | 内部 |
| `minio` | Milvus 对象存储 | `9000` / `9001` |
| `milvus` | 向量数据库 | `19530` / `9091` |
| `deploy-attu-1` | Attu 管理界面 | `3000` |

检查服务：

```powershell
docker ps
Test-NetConnection 127.0.0.1 -Port 5432
Test-NetConnection 127.0.0.1 -Port 19530
```

> 普通停止使用 `docker compose down`，**不要**使用 `docker compose down -v`，否则会删除数据卷。

### 4. 启动 Ollama

RAG 使用 Ollama 的 `qwen3-embedding:0.6b` 模型：

```powershell
ollama pull qwen3-embedding:0.6b
ollama list
```

确保 Ollama 服务运行在 `127.0.0.1:11434`。

### 5. 启动后端

```powershell
cd agent-service
uv sync
.\.venv\Scripts\python.exe app\main.py
```

> 如果本机使用自定义虚拟环境，只要已经安装了 `agent-service` 的依赖，也可以用对应解释器启动。不要直接运行 `app/agents/orchestrator.py`，它只是被 `app.main` 导入的图构建模块，不是启动入口。

后端地址：

```text
http://127.0.0.1:8001
```

健康检查：

```text
http://127.0.0.1:8001/healthy
```

预期返回：

```json
{"status": "healthy"}
```

### 6. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

访问：

```text
http://localhost:5173
```

前端默认把 `/api` 代理到：

```text
http://127.0.0.1:8001
```

如需修改，可以复制 `frontend/.env.example` 为 `.env.local`，调整 `VITE_BACKEND_HOST` 和 `VITE_BACKEND_PORT`。

演示登录：

```text
账号：abc
密码：123
显示名：nina
```

当前登录是前端演示登录，不是真实用户认证系统。

## RAG 条款入库

原始 PDF 默认不纳入 Git。要启用本地条款知识库，需要把条款文件放到：

```text
agent-service/data/raw/kb/
```

文件名应与数据库 `products.clause_name` 中记录的文件名一致。

入库前确认以下服务已启动：

- PostgreSQL
- Milvus
- Ollama
- MinerU Token 可用
- DashScope Rerank 可用

执行：

```powershell
cd agent-service
.\.venv\Scripts\python.exe scripts\ingest_rag.py
```

脚本会遍历数据库中的产品，解析对应 PDF，完成父子块切分，并把子块写入 Milvus、父块写入 PostgreSQL。

## 引用溯源

产品条款回答使用以下链路：

```text
用户问题
  → Agent 调用 query_product_clause
  → 返回条款内容和来源信息
  → Agent 在回答中引用来源 ID
  → 后端通过 SSE 发送 additional_info
  → 前端把来源 ID 渲染为 [1]、[2]
  → 点击引用显示“条款引用”抽屉
```

当前策略：

- 来源包含条款文件、章节路径、条款原文
- 同一份条款文件只显示一次引用来源
- 多个章节的来源会合并到同一份文档下
- 没有条款检索的回答不会伪造引用
- 历史消息不会重新生成旧回答，但会在读取时按当前规则整理引用

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/healthy` | 后端健康检查 |
| POST | `/api/v1/chat` | 流式聊天接口（SSE） |
| POST | `/api/v1/chat-threads` | 创建会话 |
| GET | `/api/v1/chat-threads` | 会话列表 |
| GET | `/api/v1/chat-threads/{thread_id}/messages` | 会话历史 |
| GET | `/api/v1/products` | 产品列表 |
| GET | `/api/v1/products/candidates` | 候选产品查询 |

聊天相关接口需要请求头：

```text
x-user-id: 1
```

## 主要限制

- 前端演示登录，不包含真实 JWT 认证。
- `human_handoff` Agent 目前负责转人工前的沟通和信息整理，尚未接入真实人工客服、工单或坐席系统。
- `claim` Agent 当前主要提供条款解释、保单和理赔记录查询，不能替代真实理赔提交。
- 源 PDF 和真实 API Key 不在仓库中，开启条款检索前需要自行准备。
- 当前 Docker Compose 只包含数据层服务，后端和前端在宿主机运行。

## 安全与 Git 注意事项

以下内容已被 `.gitignore` 忽略：

- `agent-service/.env`
- `deploy/.env`
- `deploy/milvus/user.yaml`
- `agent-service/data/raw/`
- `.venv/`
- `node_modules/`
- `frontend/dist/`
- `.idea/`

不要使用 `git add -f` 强制提交这些文件。真实 API Key 只应保存在本机环境变量或本地被忽略的文件中。
