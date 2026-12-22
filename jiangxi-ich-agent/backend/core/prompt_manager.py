"""
Prompt 管理器

管理所有系统提示词和动态模板：
- 从 Markdown/YAML 文件加载系统提示词
- 使用 Jinja2 模板引擎渲染动态内容
- 支持变量注入（检索结果、用户信息、上下文等）
- 支持热更新（开发模式）

目录结构：
    prompts/
    ├── system_prompts/     # 系统提示词（Markdown）
    │   ├── master.md
    │   ├── guide.md
    │   ├── qa.md
    │   └── recommend.md
    └── templates/          # 动态模板（YAML）
        └── response_templates.yaml
"""

import os
import re
from pathlib import Path
from typing import Dict, Any, Optional

import yaml
from jinja2 import Environment, BaseLoader, TemplateNotFound


class PromptManager:
    """Prompt 模板管理器"""

    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Args:
            prompts_dir: Prompt 文件根目录，默认相对于 backend 的上级目录
        """
        if prompts_dir is None:
            backend_dir = Path(__file__).parent.parent.resolve()
            self.prompts_dir = backend_dir.parent / "prompts"
        else:
            self.prompts_dir = Path(prompts_dir)

        self._system_prompts: Dict[str, str] = {}
        self._templates: Dict[str, Any] = {}
        self._jinja_env = Environment(loader=BaseLoader())

        self._load_all()

    def _load_all(self):
        """加载所有 prompt 文件"""
        self._load_system_prompts()
        self._load_templates()

    def _load_system_prompts(self):
        """加载 system_prompts/ 目录下的 .md 文件"""
        system_dir = self.prompts_dir / "system_prompts"
        if not system_dir.exists():
            return

        for md_file in sorted(system_dir.glob("*.md")):
            name = md_file.stem
            with open(md_file, "r", encoding="utf-8") as f:
                self._system_prompts[name] = f.read().strip()

    def _load_templates(self):
        """加载 templates/ 目录下的 .yaml 文件"""
        templates_dir = self.prompts_dir / "templates"
        if not templates_dir.exists():
            return

        for yaml_file in sorted(templates_dir.glob("*.yaml")):
            with open(yaml_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data:
                    self._templates.update(data)

    def reload(self):
        """热重载所有 prompt（开发调试用）"""
        self._system_prompts.clear()
        self._templates.clear()
        self._load_all()

    def get_system_prompt(self, agent_name: str, **kwargs) -> str:
        """
        获取指定 Agent 的系统提示词

        Args:
            agent_name: 如 "master", "guide", "qa", "recommend"
            **kwargs: 模板变量，会注入到提示词中

        Returns:
            渲染后的系统提示词
        """
        raw = self._system_prompts.get(agent_name)
        if raw is None:
            raise TemplateNotFound(f"未找到 Agent '{agent_name}' 的系统提示词")

        if kwargs:
            template = self._jinja_env.from_string(raw)
            return template.render(**kwargs)
        return raw

    def get_template(self, key: str, **kwargs) -> str:
        """
        获取动态模板并渲染

        Args:
            key: 模板键名，如 "welcome", "error", "thinking"
            **kwargs: 模板变量
        """
        raw = self._templates.get(key)
        if raw is None:
            raise TemplateNotFound(f"未找到模板 '{key}'")

        if isinstance(raw, str):
            if kwargs:
                template = self._jinja_env.from_string(raw)
                return template.render(**kwargs)
            return raw
        return str(raw)

    def build_messages(
        self,
        system_prompt: str,
        history: list,
        user_input: str,
        context: Optional[str] = None,
    ) -> list:
        """
        构建完整的 messages 列表（OpenAI 格式）

        Args:
            system_prompt: 系统提示词
            history: 历史对话 [{"role": "user", "content": "..."}, ...]
            user_input: 当前用户输入
            context: 检索到的知识库上下文（可选）

        Returns:
            完整的 messages 列表
        """
        messages = [{"role": "system", "content": system_prompt}]

        if context:
            messages.append({
                "role": "system",
                "content": f"【参考信息】\n{context}\n\n请基于以上参考信息回答用户问题。",
            })

        if history:
            messages.extend(history)

        messages.append({"role": "user", "content": user_input})
        return messages

    def list_agents(self) -> list:
        """列出所有已加载的 Agent 提示词名称"""
        return list(self._system_prompts.keys())

    def list_templates(self) -> list:
        """列出所有已加载的模板键名"""
        return list(self._templates.keys())


# ==================== 模块测试 ====================
if __name__ == "__main__":
    pm = PromptManager()
    print("已加载 Agents:", pm.list_agents())
    print("已加载 Templates:", pm.list_templates())

    # 测试渲染
    if "master" in pm.list_agents():
        print("\n--- master prompt 预览 ---")
        print(pm.get_system_prompt("master")[:200] + "...")
