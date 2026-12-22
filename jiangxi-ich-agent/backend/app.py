"""
江西文脉智能体 — FastAPI 主入口

提供 RESTful API：

- /api/chat          对话接口
- /api/knowledge     知识库检索
- /api/agents        Agent 状态与管理
- /health            健康检查
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# 将 backend 加入路径
BACKEND_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(BACKEND_DIR))

# 加载 .env 环境变量文件（API Key 等）
from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

# ==================== 加载配置 ====================
CONFIG_PATH = BACKEND_DIR / "config.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


config = load_config()

# ==================== 全局状态 ====================
orchestrator = None
retriever = None
prompt_manager = None

# ====================  lifespan 初始化 ====================
@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator, retriever, prompt_manager

    print("\n" + "=" * 50)
    print("江西文脉智能体 — 服务启动中...")
    print("=" * 50)

    # 1. 初始化 Prompt 管理器
    from core.prompt_manager import PromptManager
    prompt_manager = PromptManager()
    print(f"\n[1/4] Prompt 管理器初始化完成")
    print(f"  - Agents: {prompt_manager.list_agents()}")
    print(f"  - Templates: {prompt_manager.list_templates()}")

    # 2. 初始化知识库检索器
    from knowledge.indexer import Indexer
    from knowledge.retriever import Retriever
    index_path = BACKEND_DIR / "knowledge" / "index.json"
    if index_path.exists():
        indexer = Indexer()
        indexer.load(str(index_path))
        retriever = Retriever(indexer)
        stats = retriever.get_stats()
        print(f"\n[2/4] 知识库检索器初始化完成")
        print(f"  - 文档数: {stats['total_documents']}")
        print(f"  - 分片数: {stats['total_chunks']}")
        print(f"  - 类别: {', '.join(stats['categories'])}")
    else:
        print(f"\n[2/4] 警告: 知识库索引未找到 ({index_path})")
        print("  - 请先运行: python knowledge/build_index.py")

    # 3. 初始化 Agent 编排器
    try:
        from core.agent_orchestrator import AgentOrchestrator
        orchestrator = AgentOrchestrator(
            llm_config=config.get("llm", {}),
            prompt_manager=prompt_manager,
            retriever=retriever,
        )
        print(f"\n[3/4] Agent 编排器初始化完成")
    except Exception as e:
        print(f"\n[3/4] Agent 编排器初始化失败: {e}")
        print("  - 对话功能将使用降级模式（模拟回复）")
        orchestrator = None

    # 4. 注入依赖到 API 路由
    from api import chat, knowledge, agents
    chat.set_orchestrator(orchestrator)
    knowledge.set_retriever(retriever)
    agents.set_dependencies(orchestrator, prompt_manager)
    print(f"\n[4/4] API 路由依赖注入完成")

    print(f"\n{'=' * 50}")
    print("服务启动完成！")
    print(f"  - API 文档: http://localhost:{config.get('server', {}).get('port', 8000)}/docs")
    print(f"{'=' * 50}\n")

    yield

    # 关闭时清理
    print("\n服务关闭中...")


# ==================== FastAPI 应用 ====================
app = FastAPI(
    title="江西文脉智能体 API",
    description="江西省非物质文化遗产 AI 助手系统后端服务",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.get("server", {}).get("cors_origins", ["*"]),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 全局异常处理 ====================
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return {"error": "Internal Server Error", "detail": str(exc)}


# ==================== 路由注册 ====================
from api.chat import router as chat_router
from api.knowledge import router as knowledge_router
from api.agents import router as agents_router

app.include_router(chat_router, prefix="/api/chat", tags=["对话"])
app.include_router(knowledge_router, prefix="/api/knowledge", tags=["知识库"])
app.include_router(agents_router, prefix="/api/agents", tags=["Agent管理"])


# ==================== 根与健康检查 ====================
@app.get("/")
async def root():
    return {
        "name": "江西文脉智能体 API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "jiangxi-ich-agent",
        "knowledge_loaded": retriever is not None,
        "agent_ready": orchestrator is not None,
    }


# ==================== 运行入口 ====================
if __name__ == "__main__":
    import uvicorn

    server_cfg = config.get("server", {})
    uvicorn.run(
        "app:app",
        host=server_cfg.get("host", "0.0.0.0"),
        port=server_cfg.get("port", 8000),
        reload=server_cfg.get("debug", False),
    )
