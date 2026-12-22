"""
知识库数据加载器

负责加载和解析原始 JSON 数据，转换为统一的 Document 格式。
支持的数据源：
- 江西省全部非遗项目.json
- 江西省非遗传承人.json
- 精彩非遗_全部视频.json

使用方式：
    loader = DataLoader()
    documents = loader.load_all("knowledge/data/")
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class Document:
    """统一文档格式"""
    id: str
    title: str
    content: str
    source: str           # 数据来源文件名
    doc_type: str         # ich / inheritor / video
    metadata: Dict[str, Any]

    def to_dict(self) -> dict:
        return asdict(self)


class DataLoader:
    """非遗数据加载器"""

    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            self.data_dir = Path(__file__).parent / "data"
        else:
            self.data_dir = Path(data_dir)

    def load_all(self) -> List[Document]:
        """加载所有数据文件"""
        documents = []
        documents.extend(self._load_ich_items())
        documents.extend(self._load_inheritors())
        documents.extend(self._load_videos())
        return documents

    def _load_ich_items(self) -> List[Document]:
        """加载非遗项目数据"""
        docs = []
        # 加载汇总文件
        total_file = self.data_dir / "jiangxi_ich.json"
        if not total_file.exists():
            # 尝试兼容旧文件名
            total_file = self.data_dir / "江西省全部非遗项目.json"

        if total_file.exists():
            with open(total_file, "r", encoding="utf-8") as f:
                items = json.load(f)
                if isinstance(items, list):
                    for item in items:
                        docs.append(self._parse_ich_item(item))
                elif isinstance(items, dict) and "data" in items:
                    for item in items["data"]:
                        docs.append(self._parse_ich_item(item))

        return docs

    def _parse_ich_item(self, item: dict) -> Document:
        """解析单个非遗项目"""
        item_id = str(item.get("id", ""))
        title = item.get("名称", item.get("title", ""))
        category = item.get("类别", item.get("category", ""))
        level = item.get("级别", item.get("level", ""))
        city = item.get("城市", item.get("city", ""))
        batch = item.get("批次", item.get("batch", ""))
        desc = item.get("简介", item.get("description", ""))
        detail_url = item.get("详情链接", item.get("url", ""))

        # 构建结构化内容
        content_parts = [f"【{title}】"]
        if category:
            content_parts.append(f"类别：{category}")
        if level:
            content_parts.append(f"级别：{level}")
        if batch:
            content_parts.append(f"批次：{batch}")
        if city:
            content_parts.append(f"所在城市：{city}")
        if desc:
            content_parts.append(f"简介：{desc}")

        content = "\n".join(content_parts)

        return Document(
            id=f"ich-{item_id}",
            title=title,
            content=content,
            source="jiangxi_ich.json",
            doc_type="ich",
            metadata={
                "category": category,
                "level": level,
                "city": city,
                "batch": batch,
                "url": detail_url,
            }
        )

    def _load_inheritors(self) -> List[Document]:
        """加载传承人数据"""
        docs = []
        file_path = self.data_dir / "jiangxi_inheritors.json"
        if not file_path.exists():
            file_path = self.data_dir / "江西省非遗传承人.json"

        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                items = json.load(f)
                if isinstance(items, list):
                    for idx, item in enumerate(items):
                        docs.append(self._parse_inheritor(item, idx))

        return docs

    def _parse_inheritor(self, item: dict, idx: int) -> Document:
        """解析单个传承人"""
        name = item.get("姓名", item.get("name", ""))
        level = item.get("级别", item.get("level", ""))
        project = item.get("项目名称", item.get("project", ""))
        region = item.get("地区", item.get("region", ""))
        desc = item.get("简介", item.get("description", ""))

        content_parts = [f"【传承人：{name}】"]
        if level:
            content_parts.append(f"级别：{level}")
        if project:
            content_parts.append(f"代表项目：{project}")
        if region:
            content_parts.append(f"所在地区：{region}")
        if desc:
            content_parts.append(f"简介：{desc}")

        return Document(
            id=f"inheritor-{idx}",
            title=name,
            content="\n".join(content_parts),
            source="jiangxi_inheritors.json",
            doc_type="inheritor",
            metadata={
                "level": level,
                "project": project,
                "region": region,
            }
        )

    def _load_videos(self) -> List[Document]:
        """加载视频数据"""
        docs = []
        file_path = self.data_dir / "jiangxi_videos.json"
        if not file_path.exists():
            file_path = self.data_dir / "精彩非遗_全部视频.json"

        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                items = json.load(f)
                if isinstance(items, list):
                    for idx, item in enumerate(items):
                        docs.append(self._parse_video(item, idx))

        return docs

    def _parse_video(self, item: dict, idx: int) -> Document:
        """解析单个视频"""
        title = item.get("标题", item.get("title", ""))
        category = item.get("分类", item.get("category", ""))
        video_url = item.get("视频URL", item.get("video_url", ""))

        content = f"【视频：{title}】\n分类：{category}\n"

        return Document(
            id=f"video-{idx}",
            title=title,
            content=content,
            source="jiangxi_videos.json",
            doc_type="video",
            metadata={
                "category": category,
                "video_url": video_url,
            }
        )

    def get_stats(self) -> Dict[str, int]:
        """获取数据统计"""
        docs = self.load_all()
        return {
            "total": len(docs),
            "ich": len([d for d in docs if d.doc_type == "ich"]),
            "inheritor": len([d for d in docs if d.doc_type == "inheritor"]),
            "video": len([d for d in docs if d.doc_type == "video"]),
        }
