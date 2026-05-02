from __future__ import annotations

import json
import os
from typing import Any

from .models import KnowledgeExtract, SourceItem, Transcript
from .prompts import DISTILLATION_SYSTEM_PROMPT, build_distillation_prompt


def _json_from_text(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.removeprefix("json").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end >= start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


class Distiller:
    def __init__(self, provider: str, config: dict[str, Any]):
        self.provider = provider
        self.config = config

    def distill(self, item: SourceItem, transcript: Transcript, creator: str, domain: str) -> KnowledgeExtract:
        max_chars = int(self.config.get("max_transcript_chars", 45000))
        prompt = build_distillation_prompt(item.title, creator, item.platform or "unknown", transcript.text[:max_chars], domain)
        if self.provider == "anthropic":
            data = self._call_anthropic(prompt)
        elif self.provider == "gemini":
            data = self._call_gemini(prompt)
        else:
            data = self._mock_extract(item, transcript, creator)

        return KnowledgeExtract(
            item_id=item.id,
            title=item.title,
            creator=creator,
            platform=item.platform,
            source_url=item.webpage_url or item.url,
            summary_zh=data.get("summary_zh", ""),
            summary_en=data.get("summary_en", ""),
            core_cognitions=data.get("core_cognitions", []),
            methodologies=data.get("methodologies", []),
            frameworks=data.get("frameworks", []),
            mental_models=data.get("mental_models", []),
            actionable_steps=data.get("actionable_steps", []),
            representative_quotes=data.get("representative_quotes", []),
            tags=data.get("tags", []),
            confidence=float(data.get("confidence", 0.0) or 0.0),
            raw=data,
        )

    def _call_anthropic(self, prompt: str) -> dict[str, Any]:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is missing. Use provider=mock for dry-runs.")
        from anthropic import Anthropic

        client = Anthropic(api_key=api_key)
        response = client.messages.create(
            model=self.config.get("anthropic_model", "claude-3-5-sonnet-latest"),
            max_tokens=4096,
            temperature=0.2,
            system=DISTILLATION_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "\n".join(block.text for block in response.content if getattr(block, "type", "") == "text")
        return _json_from_text(text)

    def _call_gemini(self, prompt: str) -> dict[str, Any]:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is missing. Use provider=mock for dry-runs.")
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            self.config.get("gemini_model", "gemini-1.5-pro"),
            system_instruction=DISTILLATION_SYSTEM_PROMPT,
        )
        response = model.generate_content(prompt, generation_config={"temperature": 0.2})
        return _json_from_text(response.text)

    def _mock_extract(self, item: SourceItem, transcript: Transcript, creator: str) -> dict[str, Any]:
        preview = transcript.text[:300].replace("\n", " ")
        return {
            "summary_zh": f"Dry-run 示例：本内容《{item.title}》围绕 {creator} 的表达内容生成占位摘要。文本片段：{preview}",
            "summary_en": f"Dry-run sample summary for {item.title}. Replace provider=mock with anthropic or gemini for production extraction.",
            "core_cognitions": ["把零散内容压缩为可复用认知资产", "优先提取判断标准而不是普通摘要"],
            "methodologies": ["获取内容清单", "获取字幕或转写音频", "批量调用 LLM 提取结构化认知", "同步到知识库"],
            "frameworks": ["Source Adapter → Transcript → Distillation → Export → Skill"],
            "mental_models": ["知识资产化", "认知蒸馏", "工作流复利"],
            "actionable_steps": ["配置 API key", "选择内容源 adapter", "运行 distill 命令", "复核 Obsidian/Feishu 输出"],
            "representative_quotes": [],
            "tags": ["content-distillation", "signal-weaver", "dry-run"],
            "confidence": 0.5,
        }

