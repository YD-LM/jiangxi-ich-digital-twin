# 江西文脉智能体（江西非遗 AI 向导）

基于 LLM + RAG 知识库 + 多 Agent 编排的江西非遗智能问答系统。智能体"小赣"可以为用户提供非遗项目导览、知识问答、个性化推荐，以及创意闲聊引导。

## 功能特性

- **多 Agent 协作**：主控 Agent 识别意图，分发给导览/问答/推荐/闲聊 Agent
- **RAG 知识库**：139 项非遗项目 + 81 位传承人 + 16 个视频，BM25 检索 + jieba 中文分词
- **启发式闲聊**：任何话题都能巧妙引导到江西非遗（如"疯狂星期四" → 推荐非遗美食）
- **SSE 流式对话**：打字机效果，实时输出
- **知识卡片**：回复中展示关联的非遗项目卡片，点击可追问
- **CSS 动画头像**：小赣有待机/思考/说话/开心四种状态动画
- **多 LLM 支持**：通义千问（推荐）/ DeepSeek / 豆包 / OpenAI

## 目录结构

```
jiangxi-ich-agent/
├── backend/                    # 后端服务
│   ├── agents/                 # Agent 基类
│   ├── api/                    # API 路由（chat/knowledge/agents）
│   ├── core/                   # 核心逻辑（LLM/编排器/Prompt管理）
│   ├── knowledge/              # 知识库（数据/索引/检索）
│   │   └── data/               # 3 个 JSON 数据文件
│   ├── .env.example            # API Key 配置模板
│   ├── app.py                  # FastAPI 入口
│   ├── config.yaml             # 配置文件
│   └── requirements.txt        # Python 依赖
├── frontend/                   # 前端页面
│   ├── agent-ui/               # 智能体 UI 组件（CSS+JS + 形象 GIF）
│   │   └── gifs/black-cat.gif  # 小赣形象（戴礼帽像素黑猫）
│   ├── images/                 # 图片资源（轮播图）
│   └── index_with_agent.html   # 完整网站（含智能体「小赣」）
├── prompts/                    # Prompt 配置
│   ├── system_prompts/         # 5 个 Agent 的系统提示词
│   └── templates/              # 响应模板
└── docs/                       # 架构文档
```

## 环境要求

- Python 3.10+
- 任意一家 LLM 的 API Key（推荐通义千问，免费额度最大）

## 快速启动（3 步）

### 第 1 步：安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 第 2 步：配置 API Key

```bash
# 复制配置模板
copy .env.example .env
```

然后用文本编辑器打开 `.env`，填入你的 API Key。

推荐使用**通义千问**（免费 100 万 tokens）：
1. 访问 https://dashscope.aliyun.com/ 注册并获取 API Key
2. 在 `.env` 中填入：`DASHSCOPE_API_KEY=sk-你的key`
3. `backend/config.yaml` 已默认选择 DashScope / qwen-plus，并读取 `DASHSCOPE_API_KEY` 环境变量。

> 密钥只写入本机的 `backend/.env`。切换模型服务商时，同时更新本地环境变量和 `backend/config.yaml` 中的服务商、模型名及接口地址。不要提交含真实密钥的 `.env`。

### 第 3 步：启动服务

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

看到以下输出表示启动成功：
```
==================================================
江西文脉智能体 — 服务启动中...
==================================================
[1/4] Prompt 管理器初始化完成
[2/4] 知识库检索器初始化完成（文档数: 236）
[3/4] Agent 编排器初始化完成
[4/4] API 路由依赖注入完成
==================================================
服务启动完成！
```

### 打开网站

用浏览器打开 `frontend/index_with_agent.html` 即可。

页面右下角会出现智能体"小赣"的悬浮按钮，点击即可开始对话。

## 使用示例

| 你说 | 小赣会做什么 |
|------|-------------|
| "景德镇有哪些非遗？" | 搜索知识库，返回项目列表 + 知识卡片 |
| "什么是傩舞？" | 检索详细资料，流式输出解答 |
| "推荐几个传统技艺" | 个性化推荐 + 知识卡片 |
| "我想吃疯狂星期四" | 启发式引导：推荐江西非遗美食 |
| "今天天气怎么样" | 巧妙转到与天气相关的非遗话题 |

## 技术架构

```
用户输入 → 主控Agent(意图识别) → 分发
                                    ├─ 导览Agent  → 知识库检索 → LLM生成
                                    ├─ 问答Agent  → 知识库检索 → LLM生成
                                    ├─ 推荐Agent  → 知识库检索 → LLM生成
                                    └─ 闲聊Agent  → 知识库检索 → LLM创意引导
                                                                    ↓
                               SSE 流式输出 ← 前端 ReadableStream ←
```

## 常见问题

**Q: 启动报错 `ModuleNotFoundError: No module named 'xxx'`**
A: 确保在 `backend` 目录下执行了 `pip install -r requirements.txt`。

**Q: 对话返回"发送失败"**
A: 检查后端是否已启动（访问 http://127.0.0.1:8000/health），检查 `.env` 中的 API Key 是否正确。

**Q: 对话回复很慢**
A: 通义千问 qwen-turbo 模型响应最快；豆包模型较慢。

**Q: 想更换 LLM 提供商**
A: 编辑 `backend/.env` 填入新 Key，并检查 `backend/config.yaml` 里的服务商、模型名与接口地址。重启服务即可。

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/chat | 对话（非流式） |
| POST | /api/chat/stream | 对话（SSE 流式） |
| POST | /api/knowledge/search（`{query, top_k, filter_city, filter_category}`） | 知识库检索 |
| GET  | /health | 健康检查 |
| GET  | /docs | API 文档（Swagger） |
