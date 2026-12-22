"""
知识库索引构建脚本

运行方式：
    cd backend/knowledge
    python build_index.py
"""

import sys
from pathlib import Path

# 将 backend 加入路径
BACKEND_DIR = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(BACKEND_DIR))

from knowledge.loader import DataLoader
from knowledge.indexer import Indexer


def main():
    print("=" * 50)
    print("江西文脉智能体 — 知识库索引构建")
    print("=" * 50)

    # 1. 加载数据
    print("\n[1/3] 正在加载数据...")
    loader = DataLoader()
    stats = loader.get_stats()
    print(f"  - 非遗项目: {stats['ich']} 条")
    print(f"  - 传承人: {stats['inheritor']} 条")
    print(f"  - 视频: {stats['video']} 条")
    print(f"  - 总计: {stats['total']} 条")

    # 2. 构建索引
    print("\n[2/3] 正在构建 BM25 索引...")
    documents = loader.load_all()
    indexer = Indexer()
    indexer.build(documents)
    print("  - 索引构建完成")

    # 3. 保存索引
    print("\n[3/3] 正在保存索引...")
    index_path = Path(__file__).parent / "index.json"
    indexer.save(str(index_path))
    print(f"  - 索引已保存: {index_path}")

    # 统计信息
    idx_stats = indexer.get_stats()
    print(f"\n{'=' * 50}")
    print("索引统计:")
    print(f"  - 文档数: {idx_stats['total_documents']}")
    print(f"  - 分片数: {idx_stats['total_chunks']}")
    print(f"  - 类别: {', '.join(idx_stats['categories'])}")
    print(f"  - 城市: {', '.join(idx_stats['cities'])}")
    print(f"{'=' * 50}\n")

    # 简单测试检索
    print("测试检索: '景德镇制瓷'")
    from knowledge.retriever import Retriever
    retriever = Retriever(indexer)
    results = retriever.search("景德镇制瓷", top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. [{r.document.metadata.get('level', '')}] {r.document.title} (score: {r.score:.3f})")


if __name__ == "__main__":
    main()
