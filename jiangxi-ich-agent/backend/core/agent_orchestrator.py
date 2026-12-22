"""
Agent 编排器

核心调度模块，负责：
1. 接收用户输入
2. 基于关键词规则快速识别意图（无需额外LLM调用）
3. 路由分发到子 Agent
4. 协调知识库检索
5. 汇总结果返回

优化：意图识别改为关键词规则匹配，从2次LLM调用减少为1次，响应速度提升50%+
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, AsyncGenerator
from enum import Enum

from core.llm import LLMFactory
from core.prompt_manager import PromptManager
from knowledge.retriever import Retriever


class IntentType(str, Enum):
    """用户意图类型"""
    GUIDE = "guide"           # 导览/路线/介绍
    QA = "qa"                 # 知识问答
    RECOMMEND = "recommend"   # 推荐
    GREET = "greet"           # 问候/寒暄
    CHITCHAT = "chitchat"     # 闲聊/非非遗话题（启发式引导）
    UNKNOWN = "unknown"       # 兜底（极少使用）


class AgentResult:
    """Agent 执行结果"""

    def __init__(
        self,
        content: str,
        intent: IntentType,
        agent_name: str,
        context_used: bool = False,
        metadata: Optional[Dict] = None,
    ):
        self.content = content
        self.intent = intent
        self.agent_name = agent_name
        self.context_used = context_used
        self.metadata = metadata or {}


class AgentOrchestrator:
    """
    Agent 编排器

    使用方式：
        orchestrator = AgentOrchestrator(config)
        result = await orchestrator.process("我想了解景德镇的制瓷技艺")
    """

    # ==================== 意图识别关键词规则 ====================
    INTENT_KEYWORDS = {
        IntentType.RECOMMEND: [
            "推荐", "建议", "有没有什么好", "值得看", "值得了解",
            "有哪些好", "帮我选", "哪个好", "比较出名",
            "最", "排行", "必看", "不容错过", "适合",
        ],
        IntentType.GUIDE: [
            "介绍", "导览", "游览", "路线", "参观",
            "讲解", "带我看", "去看看", "了解一下",
            "是什么", "什么是", "讲讲", "说说",
            "历史", "起源", "故事", "背景", "由来",
            "流程", "工序", "制作", "怎么做", "工艺",
            "传承", "特点", "特色",
        ],
        IntentType.QA: [
            "多少", "几个", "数量", "统计", "几项",
            "区别", "对比", "差异", "一样吗",
            "什么时候", "哪年", "哪批", "几批",
            "在哪", "哪里", "哪个城市", "什么地方",
            "是谁", "谁", "传承人", "代表人",
            "为什么", "如何", "怎样", "怎么",
            "级别", "国家级", "省级", "批次",
        ],
        IntentType.GREET: [
            "你好", "您好", "hi", "hello", "嗨",
            "早上好", "下午好", "晚上好",
            "谢谢", "感谢", "thanks",
            "你是谁", "你叫什么", "你能做什么",
            "再见", "拜拜", "bye",
        ],
    }

    SITE_FEATURED_PROJECTS = {
        "婺源鱼灯": {
            "aliases": ("婺源鱼灯", "鱼灯"),
            "url": "/03-项目详情网页/project-detail-fish.html",
            "category": "传统民俗",
            "level": "站内专题",
            "city": "上饶市婺源县",
            "content": (
                "婺源鱼灯是婺源地区春节期间的重要灯彩民俗。鱼灯以竹篾扎制骨架，"
                "经过裱糊、彩绘、装灯等工序制成，巡游时以鱼群舞动寄托风调雨顺、"
                "年年有余的美好愿望。网站设有婺源鱼灯专题页，可查看影像、制作技艺"
                "和活态传承内容。"
            ),
        },
    }

    def __init__(
        self,
        llm_config: Dict,
        prompt_manager: Optional[PromptManager] = None,
        retriever: Optional[Retriever] = None,
    ):
        self.llm_factory = LLMFactory(llm_config)
        self.prompt_manager = prompt_manager or PromptManager()
        self.retriever = retriever
        self.master_llm = self.llm_factory.get_client(
            llm_config.get("default_provider", "openai")
        )
        self._sessions: Dict[str, List[Dict]] = {}
        self._site_projects = self._load_site_projects()
        self._site_project_aliases = self._build_site_project_aliases()

    async def process(
        self,
        user_input: str,
        session_id: str = "default",
        **kwargs
    ) -> AgentResult:
        """处理用户输入的主入口"""
        # 1. 获取会话上下文
        history = self._get_history(session_id)

        # 2. 基于关键词规则快速识别意图（无需LLM调用）
        intent = self._classify_intent(user_input)

        # 3. 根据意图路由
        if intent == IntentType.GUIDE:
            result = await self._run_guide_agent(user_input, history, **kwargs)
        elif intent == IntentType.QA:
            result = await self._run_qa_agent(user_input, history, **kwargs)
        elif intent == IntentType.RECOMMEND:
            result = await self._run_recommend_agent(user_input, history, **kwargs)
        elif intent == IntentType.GREET:
            result = await self._run_greet(user_input, history)
        elif intent == IntentType.CHITCHAT:
            result = await self._run_chitchat_agent(user_input, history, **kwargs)
        else:
            result = await self._run_chitchat_agent(user_input, history, **kwargs)

        # 4. 更新会话上下文
        self._update_history(session_id, user_input, result.content)

        return result

    async def process_stream(
        self,
        user_input: str,
        session_id: str = "default",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        流式处理用户输入，逐段 yield 回复文本

        前端通过 SSE 接收，实现打字机效果。
        """
        history = self._get_history(session_id)
        intent = self._classify_intent(user_input)

        # 问候直接返回，不支持流式
        if intent == IntentType.GREET:
            welcome = self.prompt_manager.get_template("welcome", name="小赣")
            self._update_history(session_id, user_input, welcome)
            yield welcome
            return

        # 导览/问答/推荐/闲聊：走流式 LLM
        if intent == IntentType.GUIDE:
            prompt_key = "guide"
            temp = 0.7
            top_k = 5
        elif intent == IntentType.QA:
            prompt_key = "qa"
            temp = 0.5
            top_k = 3
        elif intent == IntentType.RECOMMEND:
            prompt_key = "recommend"
            temp = 0.8
            top_k = 8
        else:  # CHITCHAT / UNKNOWN
            prompt_key = "chitchat"
            temp = 0.9
            top_k = 3

        context = self._search_knowledge(user_input, top_k=top_k)
        kb_results = self._search_knowledge_raw(user_input, top_k=top_k)
        system_prompt = self.prompt_manager.get_system_prompt(prompt_key)
        messages = self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history[-4:] if len(history) > 4 else history,
            user_input=user_input,
            context=context,
        )

        # 流式获取 LLM 回复
        full_response = ""
        try:
            async for chunk in self.master_llm.chat_stream(
                messages=messages,
                temperature=temp,
            ):
                full_response += chunk
                yield chunk
        except Exception as e:
            # 流式失败，降级为非流式
            try:
                full_response = await self.master_llm.chat(
                    messages=messages,
                    temperature=temp,
                )
                yield full_response
            except Exception:
                full_response = "小赣暂时遇到了一些问题，请稍后重试。"
                yield full_response

        # 流式结束后注入项目链接，发送 replace 事件让前端替换为带链接的完整文本
        try:
            full_response = self._inject_links(full_response, kb_results)
        except Exception as e:
            # 链接注入失败不影响主流程，至少保留原始 LLM 回复
            import logging
            logging.getLogger(__name__).warning(f"_inject_links failed: {e}")
        yield f"__REPLACE__{full_response}"

        # 更新会话上下文（使用注入链接后的文本）
        self._update_history(session_id, user_input, full_response)

    def _classify_intent(self, user_input: str) -> IntentType:
        """
        基于关键词规则的意图识别（替代LLM调用，速度极快）

        匹配逻辑：
        1. 遍历各意图的关键词列表，计算匹配数
        2. 取匹配最多的意图
        3. 如果都没匹配，检查是否与非遗相关（用知识库检索验证）
        """
        input_lower = user_input.lower().strip()
        scores = {}

        if self._match_featured_projects(input_lower):
            return IntentType.GUIDE

        for intent, keywords in self.INTENT_KEYWORDS.items():
            score = 0
            for kw in keywords:
                if kw in input_lower:
                    score += 1
            scores[intent] = score

        # 取最高分意图
        best_intent = max(scores, key=scores.get)
        best_score = scores[best_intent]

        if best_score > 0:
            return best_intent

        # 无关键词匹配，检查是否与非遗相关
        if self.retriever is not None:
            try:
                results = self.retriever.search(user_input, top_k=1)
                if results and results[0].score > 2.0:
                    # 有相关知识库结果，按导览处理
                    return IntentType.GUIDE
            except Exception:
                pass

        # 短文本可能是问候
        if len(input_lower) <= 10:
            return IntentType.GREET

        # 其他所有话题都走闲聊引导（启发式转到非遗）
        return IntentType.CHITCHAT

    def _search_knowledge(self, query: str, top_k: int = 5) -> Optional[str]:
        """检索知识库，返回格式化的上下文文本"""
        context_parts = self._build_featured_project_context(query)

        if self.retriever is None:
            return "\n\n---\n\n".join(context_parts) if context_parts else None

        try:
            results = self.retriever.search(query, top_k=top_k)
            for r in results:
                valid_url = self._get_site_project_url(r.document.title)
                url_line = f"详情链接：{valid_url}\n" if valid_url else ""
                context_parts.append(
                    f"【{r.document.title}】"
                    f"（类别：{r.document.metadata.get('category', '未知')}，"
                    f"级别：{r.document.metadata.get('level', '未知')}，"
                    f"城市：{r.document.metadata.get('city', '未知')}）\n"
                    f"{url_line}"
                    f"{r.document.content}"
                )
            return "\n\n---\n\n".join(context_parts) if context_parts else None
        except Exception:
            return "\n\n---\n\n".join(context_parts) if context_parts else None

    def _search_knowledge_raw(self, query: str, top_k: int = 5) -> List:
        """检索知识库，返回原始结果列表（供前端展示卡片用）"""
        if self.retriever is None:
            return []
        try:
            return self.retriever.search(query, top_k=top_k)
        except Exception:
            return []

    async def _run_guide_agent(
        self, user_input: str, history: List[Dict], **kwargs
    ) -> AgentResult:
        """运行导览 Agent（带知识库检索）"""
        context = self._search_knowledge(user_input, top_k=5)
        kb_results = self._search_knowledge_raw(user_input, top_k=8)

        system_prompt = self.prompt_manager.get_system_prompt("guide")
        messages = self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history[-4:] if len(history) > 4 else history,
            user_input=user_input,
            context=context,
        )

        response = await self.master_llm.chat(messages=messages, temperature=0.7)
        response = self._inject_links(response, kb_results)
        return AgentResult(
            content=response,
            intent=IntentType.GUIDE,
            agent_name="guide",
            context_used=context is not None,
            metadata=self._build_card_metadata(kb_results),
        )

    async def _run_qa_agent(
        self, user_input: str, history: List[Dict], **kwargs
    ) -> AgentResult:
        """运行问答 Agent（带知识库检索）"""
        context = self._search_knowledge(user_input, top_k=3)
        kb_results = self._search_knowledge_raw(user_input, top_k=5)

        system_prompt = self.prompt_manager.get_system_prompt("qa")
        messages = self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history[-4:] if len(history) > 4 else history,
            user_input=user_input,
            context=context,
        )

        response = await self.master_llm.chat(messages=messages, temperature=0.5)
        response = self._inject_links(response, kb_results)
        return AgentResult(
            content=response,
            intent=IntentType.QA,
            agent_name="qa",
            context_used=context is not None,
            metadata=self._build_card_metadata(kb_results),
        )

    async def _run_recommend_agent(
        self, user_input: str, history: List[Dict], **kwargs
    ) -> AgentResult:
        """运行推荐 Agent（带知识库检索）"""
        context = self._search_knowledge(user_input, top_k=8)
        kb_results = self._search_knowledge_raw(user_input, top_k=10)

        system_prompt = self.prompt_manager.get_system_prompt("recommend")
        messages = self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history[-4:] if len(history) > 4 else history,
            user_input=user_input,
            context=context,
        )

        response = await self.master_llm.chat(messages=messages, temperature=0.8)
        response = self._inject_links(response, kb_results)
        return AgentResult(
            content=response,
            intent=IntentType.RECOMMEND,
            agent_name="recommend",
            context_used=context is not None,
            metadata=self._build_card_metadata(kb_results),
        )

    async def _run_greet(
        self, user_input: str, history: List[Dict]
    ) -> AgentResult:
        """处理问候/闲聊"""
        welcome = self.prompt_manager.get_template("welcome", name="小赣")
        return AgentResult(
            content=welcome,
            intent=IntentType.GREET,
            agent_name="greet",
        )

    async def _run_chitchat_agent(
        self, user_input: str, history: List[Dict], **kwargs
    ) -> AgentResult:
        """
        闲聊引导 Agent（启发式引导）

        无论用户聊什么，都先回应，再巧妙引导到江西非遗话题。
        使用较高 temperature 增加创意性。
        """
        # 检索知识库（尝试从用户输入中提取关键词搜索）
        context = self._search_knowledge(user_input, top_k=3)

        system_prompt = self.prompt_manager.get_system_prompt("chitchat")
        messages = self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history[-4:] if len(history) > 4 else history,
            user_input=user_input,
            context=context,
        )

        try:
            response = await self.master_llm.chat(
                messages=messages, temperature=0.9, max_tokens=300
            )
            return AgentResult(
                content=response,
                intent=IntentType.CHITCHAT,
                agent_name="chitchat",
                context_used=context is not None,
            )
        except Exception as e:
            # LLM 失败时用模板兜底
            fallback = self.prompt_manager.get_template("chitchat_fallback")
            return AgentResult(
                content=fallback,
                intent=IntentType.CHITCHAT,
                agent_name="chitchat",
            )

    def _build_card_metadata(self, kb_results: List) -> Optional[Dict]:
        """从知识库结果构建前端卡片元数据"""
        if not kb_results:
            return None

        cards = []
        for r in kb_results:
            if not self._get_site_project_url(r.document.title):
                continue
            cards.append({
                "title": r.document.title,
                "category": r.document.metadata.get("category", ""),
                "level": r.document.metadata.get("level", ""),
                "city": r.document.metadata.get("city", ""),
                "id": r.document.id,
            })
        return {"knowledge_cards": cards} if cards else None

    def _load_site_projects(self) -> Dict[str, Dict[str, str]]:
        """
        从前端实际使用的项目数据建立链接白名单。

        Returns:
            以项目名称为键的站内项目映射。
        """
        project_data_path = (
            Path(__file__).resolve().parents[3]
            / "江西非遗数据_清洗版"
            / "01-非遗项目"
            / "江西省全部非遗项目.json"
        )
        with project_data_path.open("r", encoding="utf-8") as project_file:
            project_rows = json.load(project_file)

        projects = {}
        for row in project_rows:
            title = str(row.get("名称", "")).strip()
            url = str(row.get("详情链接", "")).strip()
            if title and url:
                projects[title] = {"title": title, "url": url}

        for title, project in self.SITE_FEATURED_PROJECTS.items():
            projects[title] = {"title": title, "url": project["url"]}
        return projects

    def _build_site_project_aliases(self) -> Dict[str, str]:
        """
        建立项目正式名称和专题别名到正式名称的映射。

        Returns:
            以名称或别名为键、正式项目名为值的映射。
        """
        aliases = {
            self._normalize_project_name(title): title
            for title in self._site_projects
        }
        for title, project in self.SITE_FEATURED_PROJECTS.items():
            for alias in project["aliases"]:
                aliases[self._normalize_project_name(alias)] = title
        return aliases

    def _match_featured_projects(self, text: str) -> List[Dict[str, Any]]:
        """
        匹配用户文本中出现的站内专题名称或别名。

        Args:
            text: 用户查询或回复文本。

        Returns:
            去重后的专题配置列表。
        """
        matches = []
        matched_titles = set()
        for title, project in self.SITE_FEATURED_PROJECTS.items():
            if title in matched_titles:
                continue
            if any(alias in text for alias in project["aliases"]):
                matches.append({"title": title, **project})
                matched_titles.add(title)
        return matches

    def _build_featured_project_context(self, query: str) -> List[str]:
        """
        为站内专题构建可直接交给大模型的知识上下文。

        Args:
            query: 用户查询文本。

        Returns:
            已格式化的专题上下文列表。
        """
        context_parts = []
        for project in self._match_featured_projects(query):
            context_parts.append(
                f"【{project['title']}】"
                f"（类别：{project['category']}，级别：{project['level']}，"
                f"城市：{project['city']}）\n"
                f"详情链接：{project['url']}\n"
                f"{project['content']}"
            )
        return context_parts

    def _get_site_project_url(self, title_or_alias: str) -> Optional[str]:
        """
        按正式名称或别名获取已验证的站内项目链接。

        Args:
            title_or_alias: 项目名称或专题别名。

        Returns:
            项目存在时返回规范链接，否则返回 None。
        """
        normalized_name = self._normalize_project_name(title_or_alias)
        title = self._site_project_aliases.get(normalized_name)
        return self._site_projects[title]["url"] if title else None

    @staticmethod
    def _normalize_project_name(name: str) -> str:
        """
        统一项目名称中的空白及常见书名括号。

        Args:
            name: 待规范化的项目名称。

        Returns:
            可用于精确比较的项目名称。
        """
        return re.sub(r'[\s《》「」【】()（）]', '', name)

    def _inject_links(self, text: str, kb_results: List) -> str:
        """
        在 LLM 回复中自动注入项目链接。
        1. 仅收集站内真实存在的项目链接
        2. 校正已知项目链接，移除未知项目链接
        3. 为回复中的已知项目名补充链接
        """
        # 只收集网站项目数据中真实存在的项目，知识库旧记录不得生成链接。
        links = []
        seen_titles = set()

        if kb_results:
            for r in kb_results:
                title = r.document.title
                url = self._get_site_project_url(title)
                if url and title and title not in seen_titles:
                    links.append((len(title), title, url))
                    seen_titles.add(title)

        for project in self._match_featured_projects(text):
            title = project["title"]
            if title not in seen_titles:
                links.append((len(title), title, project["url"]))
                seen_titles.add(title)

        # 按名称长度降序（先替换长的，避免短名干扰）
        links.sort(key=lambda x: x[0], reverse=True)

        # 已存在的 Markdown 链接必须通过项目名称白名单，否则降级为普通文本。
        def validate_llm_link(match):
            link_text = match.group(1).strip()
            valid_url = self._get_site_project_url(link_text)
            if valid_url:
                return f"[{link_text}]({valid_url})"
            return link_text

        llm_link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
        text = llm_link_pattern.sub(validate_llm_link, text)

        # ===== 第二步：把 【项目名】整体替换为链接 =====
        for _, title, url in links:
            bracket_pattern = re.compile(r'【' + re.escape(title) + r'】')
            text = bracket_pattern.sub(f"[{title}]({url})", text)

        # ===== 第三步：补充替换未加【】且未被链接的项目名 =====
        for _, title, url in links:
            if f"]({url})" in text:
                continue  # 已有该链接，跳过
            pattern = re.compile(r'(?<!\[)' + re.escape(title) + r'(?!\])')
            text = pattern.sub(f"[{title}]({url})", text)

        return text

    # ==================== 会话管理 ====================
    def _get_history(self, session_id: str) -> List[Dict]:
        return self._sessions.get(session_id, [])

    def _update_history(self, session_id: str, user_input: str, assistant_reply: str):
        if session_id not in self._sessions:
            self._sessions[session_id] = []

        self._sessions[session_id].append({"role": "user", "content": user_input})
        self._sessions[session_id].append({"role": "assistant", "content": assistant_reply})

        max_turns = 10
        if len(self._sessions[session_id]) > max_turns * 2:
            self._sessions[session_id] = self._sessions[session_id][-max_turns * 2:]

    def clear_session(self, session_id: str):
        self._sessions.pop(session_id, None)

    def get_session_stats(self) -> Dict[str, Any]:
        return {
            "active_sessions": len(self._sessions),
            "session_ids": list(self._sessions.keys()),
        }
