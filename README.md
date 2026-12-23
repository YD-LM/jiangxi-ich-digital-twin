<div align="center">

# 🏛️ 江西文脉 · 非遗历史数字展示与智能问答平台

**非遗专题展示站 × MediaPipe 手势交互 × FastAPI + BM25 多 Agent 智能导览「小赣」**

![HTML5](https://img.shields.io/badge/Frontend-HTML_/_CSS_/_JS-E34F26?style=flat-square&logo=html5&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![RAG](https://img.shields.io/badge/RAG-BM25_+_jieba-3776AB?style=flat-square)
![MediaPipe](https://img.shields.io/badge/CV-MediaPipe_Hands-4285F4?style=flat-square)
![Award](https://img.shields.io/badge/Award-新生创客大赛_东南赛区三等奖-FFA657?style=flat-square)

</div>

> 围绕江西陶瓷、美食、傩戏、鱼灯、夏布等非遗内容，将**文化专题网页、指尖手势交互实验**与**可流式对话的非遗 AI 向导「小赣」**整合为一体。

---

## 🖼️ 界面与架构展示

| 江西文脉首页专题与「小赣」AI 问答助手 | 傩戏壁画互动页面 |
| --- | --- |
| ![江西文脉首页专题与非遗 AI 问答助手](assets/screenshot-1.png) | ![傩戏壁画互动页面](assets/screenshot-2.png) |

### 「小赣」多 Agent + BM25 RAG 架构

![小赣非遗智能问答系统架构图](assets/agent-architecture.png)

---

## 🛠️ 技术栈与选型

| 层级 | 技术 | 用途与选型原因 |
| --- | --- | --- |
| 专题前端 | 原生 HTML / CSS / JavaScript | 零构建部署，快速实现响应式导航、媒体播放与 27+ 非遗项目详情页 |
| 交互实验 | Three.js / WebGL / Canvas / MediaPipe Hands | 打造傩戏、夏布绣、剪纸、瓷绘、木偶戏等手势交互；无摄像头时自动降级为鼠标/键盘控制 |
| 智能体后端 | Python 3.10+ / FastAPI / Uvicorn | 提供非流式对话、SSE 流式输出与知识检索 API，自带 Swagger 文档 |
| 知识检索 (RAG) | BM25 + `jieba` 中文分词 + 自定义词典 | 轻量离线索引 **139 项非遗 + 81 位传承人 + 16 个视频（共 236 文档）**，无需重型向量库 |
| 大模型适配 | OpenAI 兼容接口（DashScope / DeepSeek / OpenAI） | 通过本地 `.env` 与 `config.yaml` 灵活切换服务商，仓库零密钥 |

---

## 📁 目录结构（已规范化命名）

```text
.
├── ich-web/                  # 主站网页、27+ 项目详情页、清洗后的 JSON 数据与图像资源
│   ├── index_b.html          # 主站入口
│   ├── serve.py              # 本地无缓存静态服务器
│   ├── 01-非遗项目/          # 非遗项目数据
│   ├── 02-传承人/            # 传承人数据
│   ├── 03-项目详情网页/      # 专题详情 HTML 页面
│   ├── 04-图片资源/          # 分类整理的图片资源
│   ├── 江右人文/             # 翻书风格历史人文子站
│   └── 萍乡湘东傩文化展示/   # 傩文化专题展示页
├── gesture-interaction/      # 指尖元境手势交互模块（已统一英文目录命名）
│   ├── nuoxi/                # 傩戏交互
│   ├── quanfeng-lantern/     # 全丰花灯
│   ├── paper-cutting/        # 剪纸（Vite + TS 配置）
│   ├── xiabu-embroidery/     # 夏布绣
│   ├── porcelain-blossom/    # 指尖瓷花绽放
│   ├── jingdezhen-porcelain/ # 景德镇瓷器
│   ├── shadow-puppet/        # 皮影戏素材
│   ├── ganxian-puppet/       # 赣县木偶戏
│   ├── porcelain-painting.html
│   └── wengang-brush.html
├── jiangxi-ich-agent/        # 「小赣」多 Agent + BM25 RAG 问答系统
│   ├── backend/              # FastAPI 服务、Agent 编排、BM25 检索与 .env.example
│   ├── frontend/             # 独立对话挂件与集成页面
│   ├── prompts/              # 5 个 Agent 的系统提示词与回复模板
│   ├── docs/                 # ARCHITECTURE.md / ROADMAP.md
│   └── start-backend.bat     # Windows 一键启动后端
└── assets/                   # README 截图与架构图
```

---

## 👤 我的核心贡献

- **数据与知识库构建**：整理非遗文献、图像与工艺工序，形成可检索的结构化 JSON 数据（139 项非遗、81 位传承人、16 个视频），配合 `jieba` 自定义词典提升专有名词分词准确率。
- **前端展示与多端适配**：使用原生 HTML/CSS/JS 完成主站导航、专题详情与媒体交互，兼容桌面与移动端视口。
- **AI 问答系统接入与联调**：接入 FastAPI + BM25 + SSE 流式对话组件，支持关联知识卡片追问与启发式闲聊引导；排查三维、AR/VR 与手势模块的兼容性与资源路径问题。

---

## 🚀 本地运行指南

### 1. 浏览非遗主站

```bash
cd ich-web
python serve.py
# 浏览器访问 http://localhost:8080/index_b.html
```

> 摄像头手势页面需在浏览器授权摄像头访问；无摄像头时仍可用鼠标或键盘体验。

### 2. 启动「小赣」问答后端（Python 3.10+）

```bash
cd jiangxi-ich-agent/backend
pip install -r requirements.txt
cp .env.example .env
# 在本地 .env 中填入 DASHSCOPE_API_KEY（仓库不包含真实密钥）
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

启动后访问 `http://127.0.0.1:8000/health` 验证状态，访问 `http://127.0.0.1:8000/docs` 查看 Swagger API 文档。

---

## 📝 迭代历程

| 时间 | 里程碑 |
| --- | --- |
| `2026-12-22` | 公开精选网站源码、手势交互模块、知识库与问答组件，移除 URL 签名并替换为安全环境变量模板；补充项目截图 |
| `2026-12-23` | 规范目录命名：`江西非遗数据_清洗版/` → `ich-web/`、`指尖元境手势交互源代码/` → `gesture-interaction/`、`启动后端.bat` → `start-backend.bat`，并统一手势交互子目录英文命名；补充多 Agent 架构图与面试官可读 README |

## ⚠️ 公开范围与后续计划

- 为控制仓库体积与保护素材版权，部分原始演示视频与大型媒体归档未纳入公开版本。
- `ich-web/` 内部仍保留 `01-非遗项目/`、`04-图片资源/` 等编号路径以保证 33+ 静态页面与后端脚本零破坏运行，后续可配合统一构建脚本进一步标准化。
