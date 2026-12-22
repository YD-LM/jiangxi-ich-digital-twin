"""
知识库 API 路由

提供：
- POST /api/knowledge/search   知识库检索
- GET  /api/knowledge/stats    知识库统计
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional

router = APIRouter()

# TODO: 注入知识库检索器实例
_retriever = None


def set_retriever(retriever):
    """设置检索器实例"""
    global _retriever
    _retriever = retriever


# ==================== 请求/响应模型 ====================
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200, description="检索关键词")
    top_k: int = Field(default=5, ge=1, le=20, description="返回结果数量")
    filter_city: Optional[str] = Field(default=None, description="按城市筛选")
    filter_category: Optional[str] = Field(default=None, description="按类别筛选")


class SearchResultItem(BaseModel):
    id: str
    title: str
    category: Optional[str]
    city: Optional[str]
    level: Optional[str]
    content: str
    score: float


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]
    total: int


class StatsResponse(BaseModel):
    total_documents: int
    total_chunks: int
    categories: List[str]
    cities: List[str]


# ==================== API 端点 ====================
@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    """
    知识库检索

    支持关键词检索 + 元数据筛选（城市、类别）。
    """
    if _retriever is None:
        # 暂无检索器，返回占位数据
        return SearchResponse(
            query=req.query,
            results=[],
            total=0,
        )

    try:
        raw_results = _retriever.search(
            query=req.query,
            top_k=req.top_k,
            filters={
                "city": req.filter_city,
                "category": req.filter_category,
            },
        )
        # 检索器返回 knowledge.retriever.SearchResult 对象，
        # 需转为 dict 才能被 Pydantic 的 SearchResultItem 校验接收
        results = [r.to_dict() for r in raw_results]
        return SearchResponse(
            query=req.query,
            results=results,
            total=len(results),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")


@router.get("/stats", response_model=StatsResponse)
async def stats():
    """
    获取知识库统计信息
    """
    if _retriever is None:
        return StatsResponse(
            total_documents=0,
            total_chunks=0,
            categories=[],
            cities=[],
        )

    return _retriever.get_stats()
