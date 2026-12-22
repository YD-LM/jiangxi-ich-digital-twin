"""
知识库索引构建器

构建 BM25 全文索引，支持后续快速检索。

使用方式：
    from knowledge.loader import DataLoader
    from knowledge.indexer import Indexer

    docs = DataLoader().load_all()
    indexer = Indexer()
    indexer.build(docs)
    indexer.save("knowledge/index.json")
"""

import json
import re
from pathlib import Path
from typing import List, Dict

import jieba
from rank_bm25 import BM25Okapi

from knowledge.loader import Document

# 加载非遗领域专用词典
_dict_path = Path(__file__).parent / "custom_dict.txt"
if _dict_path.exists():
    jieba.load_userdict(str(_dict_path))
jieba.initialize()


class Indexer:
    """BM25 索引构建器（使用 jieba 中文分词）"""

    def __init__(self):
        self.bm25: BM25Okapi = None
        self.documents: List[Document] = []
        self.tokenized_corpus: List[List[str]] = []

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """
        使用 jieba 进行中文分词，提升检索准确率

        相比单字分词，jieba 能识别"景德镇""制瓷技艺""非遗"等词语，
        使 BM25 的词频统计更精确。
        """
        # 去除标点和特殊字符，保留中英文和数字
        text = re.sub(r"[^\w\s\u4e00-\u9fff]", " ", text)
        # jieba 分词
        words = jieba.cut(text.strip(), cut_all=False)
        # 过滤空白和单字符标点，转小写
        tokens = [w.lower().strip() for w in words if w.strip()]
        return tokens

    def build(self, documents: List[Document]):
        """构建 BM25 索引"""
        self.documents = documents
        self.tokenized_corpus = [
            self._tokenize(doc.content) for doc in documents
        ]
        self.bm25 = BM25Okapi(self.tokenized_corpus)

    def save(self, path: str):
        """保存索引（仅保存文档元数据，BM25 需重新构建）"""
        data = {
            "documents": [doc.to_dict() for doc in self.documents],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, path: str):
        """加载索引并重建 BM25"""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.documents = [Document(**d) for d in data["documents"]]
        self.tokenized_corpus = [
            self._tokenize(doc.content) for doc in self.documents
        ]
        self.bm25 = BM25Okapi(self.tokenized_corpus)

    def get_stats(self) -> Dict:
        """获取索引统计"""
        categories = set()
        cities = set()
        for doc in self.documents:
            meta = doc.metadata
            if meta.get("category"):
                categories.add(meta["category"])
            if meta.get("city"):
                cities.add(meta["city"])

        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.tokenized_corpus),
            "categories": sorted(categories),
            "cities": sorted(cities),
        }
