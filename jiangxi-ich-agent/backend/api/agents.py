"""
Agent 管理 API 路由

提供：
- GET  /api/agents          列出所有可用 Agent
- GET  /api/agents/{name}   获取指定 Agent 信息
- POST /api/agents/{name}/invoke  直接调用指定 Agent（调试用）
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

router = APIRouter()

_orchestrator = None
_prompt_manager = None


def set_dependencies(orchestrator, prompt_manager):
    """注入依赖"""
    global _orchestrator, _prompt_manager
    _orchestrator = orchestrator
    _prompt_manager = prompt_manager


# ==================== 响应模型 ====================
class AgentInfo(BaseModel):
    name: str
    description: str
    status: str  # active / inactive


class AgentListResponse(BaseModel):
    agents: List[AgentInfo]


class AgentInvokeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    session_id: str = Field(default="debug")


class AgentInvokeResponse(BaseModel):
    reply: str
    agent: str
    intent: str


# ==================== API 端点 ====================
@router.get("", response_model=AgentListResponse)
async def list_agents():
    """
    列出系统中所有可用的 Agent
    """
    agents = []

    if _prompt_manager:
        for name in _prompt_manager.list_agents():
            # 简单映射描述
            desc_map = {
                "master": "意图识别与Agent分发",
                "guide": "非遗项目导览与路线规划",
                "qa": "基于知识库的知识问答",
                "recommend": "个性化非遗项目推荐",
            }
            agents.append(AgentInfo(
                name=name,
                description=desc_map.get(name, "未知Agent"),
                status="active",
            ))

    return AgentListResponse(agents=agents)


@router.get("/{name}")
async def get_agent(name: str):
    """
    获取指定 Agent 的详细信息
    """
    if _prompt_manager is None:
        raise HTTPException(status_code=503, detail="Prompt 管理器未初始化")

    if name not in _prompt_manager.list_agents():
        raise HTTPException(status_code=404, detail=f"Agent '{name}' 不存在")

    prompt_preview = _prompt_manager.get_system_prompt(name)[:300] + "..."

    return {
        "name": name,
        "status": "active",
        "prompt_preview": prompt_preview,
    }


@router.post("/{name}/invoke", response_model=AgentInvokeResponse)
async def invoke_agent(name: str, req: AgentInvokeRequest):
    """
    直接调用指定 Agent（调试用，跳过意图识别）
    """
    if _orchestrator is None:
        raise HTTPException(status_code=503, detail="Agent 编排器未初始化")

    # TODO: 实现直接调用指定 Agent 的逻辑
    # 当前简化处理：走正常流程但强制指定 agent
    return AgentInvokeResponse(
        reply=f"[调试模式] Agent '{name}' 收到消息: {req.message}",
        agent=name,
        intent="debug",
    )
