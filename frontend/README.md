# Frontend

安心保保险商城和 AI 智能顾问前端，使用 React + TypeScript + Vite + Ant Design。

完整项目说明见根目录 [README.md](../README.md)。

## 本地运行

先确保后端已启动在 `http://127.0.0.1:8001`。

```powershell
cd frontend
npm install
npm run dev
```

访问：

```text
http://localhost:5173
```

登录页面使用演示账号：

```text
账号：abc
密码：123
显示名：nina
```

当前账号密码字段为只读演示登录，点击登录即可进入，不包含真实认证功能。

## 后端地址配置

开发服务器默认把 `/api` 代理到 `http://127.0.0.1:8001`。

如需修改，复制 `.env.example` 为 `.env.local`，然后修改：

```dotenv
VITE_BACKEND_HOST=127.0.0.1
VITE_BACKEND_PORT=8001
```

## 生产构建

```powershell
npm run build
npm run preview
```

构建产物位于 `dist/`，该目录已被 Git 忽略。

## 引用展示

后端通过 SSE 的 `additional_info` 事件返回条款来源，前端负责：

- 将来源 ID 渲染为正文中的 `[1]`、`[2]` 等引用
- 在消息底部显示“引用来源”
- 点击引用打开右侧“条款引用”抽屉
- 同一份条款 PDF 只显示一个引用来源条目

## 说明

仓库中的 `Dockerfile`、`nginx.conf` 和 `.dockerignore` 可单独用于前端容器化，但当前 `deploy/docker-compose.yml` 不包含 `frontend` 服务，因此本地开发请使用 `npm run dev`，不要执行 `docker compose up frontend`。
