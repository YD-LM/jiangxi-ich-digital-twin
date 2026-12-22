"""
知识库检索器

基于 BM25 的混合检索，支持关键词匹配 + 元数据筛选。

使用方式：
    from knowledge.indexer import Indexer
    from knowledge.retriever import Retriever

    indexer = Indexer()
    indexer.load("knowledge/index.json")

    retriever = Retriever(indexer)
    results = retriever.search("景德镇制瓷", top_k=5)
"""

from typing import List, Dict, Optional

from knowledge.indexer import Indexer, Document


class SearchResult:
    """检索结果"""

    def __init__(self, document: Document, score: float):
        self.document = document
        self.score = score

    def to_dict(self) -> dict:
        return {
            "id": self.document.id,
            "title": self.document.title,
            "category": self.document.metadata.get("category"),
            "city": self.document.metadata.get("city"),
            "level": self.document.metadata.get("level"),
            "content": self.document.content[:300] + "..." if len(self.document.content) > 300 else self.document.content,
            "score": round(self.score, 4),
        }


class Retriever:
    """知识库检索器"""

    def __init__(self, indexer: Indexer):
        self.indexer = indexer

    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Optional[str]]] = None,
    ) -> List[SearchResult]:
        """
        检索知识库

        Args:
            query: 查询文本
            top_k: 返回结果数量
            filters: 元数据筛选，如 {"city": "景德镇市", "category": "传统技艺"}

        Returns:
            检索结果列表
        """
        if self.indexer.bm25 is None:
            return []

        # 1. BM25 检索
        tokenized_query = self.indexer._tokenize(query)
        scores = self.indexer.bm25.get_scores(tokenized_query)

        # 2. 获取所有文档分数并排序
        doc_scores = []
        for idx, doc in enumerate(self.indexer.documents):
            score = scores[idx]

            # 3. 应用筛选器
            if filters:
                match = True
                for key, value in filters.items():
                    if value and doc.metadata.get(key) != value:
                        match = False
                        break
                if not match:
                    continue

            doc_scores.append((doc, score))

        # 4. 按分数排序，取 top_k
        doc_scores.sort(key=lambda x: x[1], reverse=True)
        top_results = doc_scores[:top_k]

        return [SearchResult(doc, score) for doc, score in top_results]

    def get_stats(self) -> Dict:
        """获取检索器统计信息"""
        return self.indexer.get_stats()
