"""
对话 API 路由

提供：
- POST /api/chat            发送消息，获取回复
- POST /api/chat/stream     流式对话（SSE）
- DELETE /api/chat/{session_id}  清空会话
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

router = APIRouter()

# 从 app.py 的 lifespan 注入
_orchestrator = None

# 降级模式：模拟回复（无 LLM 时启用）
_mock_replies = {
    "你好": "您好！我是小赣，您的江西非遗向导。请问今天想了解什么？",
    "景德镇": "景德镇是举世闻名的瓷都，拥有22项非遗项目，其中18项为国家级。最具代表性的当属「景德镇手工制瓷技艺」，72道工序代代相传。",
    "傩舞": "傩舞是江西极具特色的传统舞蹈，「南丰跳傩」是国家级非遗，表演者戴着古朴的傩面具，动作粗犷有力。",
    "推荐": "为您推荐：\n1. 景德镇手工制瓷技艺（国家级）\n2. 南丰跳傩（国家级）\n3. 瑞昌剪纸（国家级）\n4. 婺源晒秋习俗（省级）\n5. 赣南客家擂茶（国家级）",
}


def _get_mock_reply(message: str) -> str:
    """获取模拟回复"""
    msg_lower = message.lower()
    for key, reply in _mock_replies.items():
        if key in msg_lower:
            return reply
    return f'您说"{message}"，小赣记下了！目前知识库已加载，后续接入大模型后将为您提供更精准的解答。您可以试试问我：景德镇有哪些非遗？什么是傩舞？'


def set_orchestrator(orch):
    """设置编排器实例（由 app.py 调用）"""
    global _orchestrator
    _orchestrator = orch


# ==================== 请求/响应模型 ====================
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="用户消息")
    session_id: str = Field(default="default", description="会话ID")
    history: Optional[List[Dict[str, str]]] = Field(default=None, description="历史消息")


class ChatResponse(BaseModel):
    reply: str = Field(..., description="AI 回复")
    intent: str = Field(..., description="识别到的意图")
    agent: str = Field(..., description="处理该请求的 Agent")
    session_id: str = Field(..., description="会话ID")
    context_used: bool = Field(default=False, description="是否使用了知识库")
    knowledge_cards: Optional[List[Dict[str, str]]] = Field(
        default=None, description="检索到的知识库卡片"
    )


class ChatStreamResponse(BaseModel):
    # SSE 流式响应不直接使用此模型，仅用于文档
    pass


# ==================== API 端点 ====================
@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    发送消息，获取 AI 回复（非流式）
    """
    if _orchestrator is None:
        # 降级模式：使用模拟回复
        return ChatResponse(
            reply=_get_mock_reply(req.message),
            intent="fallback",
            agent="mock",
            session_id=req.session_id,
        )

    try:
        result = await _orchestrator.process(
            user_input=req.message,
            session_id=req.session_id,
        )
        # 提取知识卡片
        cards = None
        if result.metadata and "knowledge_cards" in result.metadata:
            cards = result.metadata["knowledge_cards"]

        return ChatResponse(
            reply=result.content,
            intent=result.intent.value,
            agent=result.agent_name,
            session_id=req.session_id,
            context_used=result.context_used,
            knowledge_cards=cards,
        )
    except Exception as e:
        # 打印完整错误信息到服务器日志
        import traceback
        print(f"[CHAT ERROR] {type(e).__name__}: {e}")
        traceback.print_exc()
        # 出错时也降级到模拟回复
        return ChatResponse(
            reply=_get_mock_reply(req.message),
            intent="error",
            agent="fallback",
            session_id=req.session_id,
        )


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    """
    流式对话（SSE）

    返回 text/event-stream 格式，前端可用 fetch + ReadableStream 接收。
    每个事件格式: data: {"chunk": "文本片段"}\\n\\n
    结束事件: data: {"done": true}\\n\\n
    """
    import json
    from fastapi.responses import StreamingResponse

    if _orchestrator is None:
        async def mock_stream():
            reply = _get_mock_reply(req.message)
            # 模拟逐句流式
            import re
            chunks = re.split(r'([。！？\n])', reply)
            for i in range(0, len(chunks) - 1, 2):
                text = chunks[i] + (chunks[i + 1] if i + 1 < len(chunks) else '')
                yield f"data: {json.dumps({'chunk': text}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
        return StreamingResponse(mock_stream(), media_type="text/event-stream")

    async def event_generator():
        try:
            async for chunk in _orchestrator.process_stream(
                user_input=req.message,
                session_id=req.session_id,
            ):
                data = {"chunk": chunk}
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/{session_id}")
async def clear_session(session_id: str):
    """
    清空指定会话的上下文
    """
    if _orchestrator is None:
        raise HTTPException(status_code=503, detail="Agent 编排器未初始化")

    _orchestrator.clear_session(session_id)
    return {"message": f"会话 {session_id} 已清空"}


@router.get("/sessions")
async def list_sessions():
    """
    获取当前活跃的会话列表（调试用）
    """
    if _orchestrator is None:
        raise HTTPException(status_code=503, detail="Agent 编排器未初始化")

    return _orchestrator.get_session_stats()
