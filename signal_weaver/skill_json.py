from __future__ import annotations

import json
from pathlib import Path

from .models import KnowledgeExtract


def build_skill_json(name: str, extracts: list[KnowledgeExtract]) -> dict:
    return {
        "schema": "nuwa.skill/v1",
        "name": name,
        "display_name": "Signal Weaver / 创作者内容认知蒸馏",
        "description": "从创作者视频、播客、访谈、课程或文章转录文本中提取认知、方法论、框架、行动步骤，并沉淀为可复用 Agent Skill。Bilibili 是内置示例 source adapter。",
        "triggers": [
            "content distillation",
            "creator knowledge extraction",
            "Bilibili UP主蒸馏",
            "methodology extraction from transcripts",
            "Obsidian knowledge base export",
        ],
        "inputs": {
            "source": "bilibili today; extensible to youtube, podcast, rss, local transcript",
            "source_url": "Creator/channel/feed/content URL",
            "max_items": "Number of recent items to process",
            "llm_provider": "anthropic | gemini | mock",
            "export_targets": ["obsidian", "feishu_bitable", "nuwa_skill_json"],
        },
        "workflow": [
            "Use a source adapter to list creator content items.",
            "Download subtitles when available; otherwise download audio.",
            "Use faster-whisper to transcribe audio into timestamped text.",
            "Batch-call Claude or Gemini to extract cognitions, methodologies, frameworks, quotes, tags, and action steps.",
            "Export structured notes to Obsidian and optionally Feishu Bitable.",
            "Generate bilingual README and 女娲.skill JSON for agent reuse.",
        ],
        "outputs": {
            "extract_count": len(extracts),
            "extracts": [extract.model_dump() for extract in extracts],
        },
        "safety": {
            "api_keys": "Never hardcode API keys. Use .env or environment variables.",
            "copyright": "Respect platform terms, creator rights, and private/member-only content restrictions.",
            "review": "Human-review extracted claims before publishing or making business decisions.",
        },
    }


def write_skill_json(path: str | Path, name: str, extracts: list[KnowledgeExtract]) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(build_skill_json(name, extracts), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def write_bilingual_readme(path: str | Path, skill_name: str) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        f"""# {skill_name}

## 中文说明

这是一个用于创作者内容认知蒸馏的自动化 Skill。它接收内容源链接，自动抓取内容清单、下载字幕或音频、使用 faster-whisper 转录，并通过 Claude 或 Gemini 提取结构化认知、方法论、框架、代表性表达和可执行步骤。

Bilibili UP主空间是当前内置示例。后续可以按 `signal_weaver/sources/` 目录中的 adapter 结构扩展 YouTube、播客 RSS、本地转录文本、文章等来源。

### 使用场景

- 将高价值创作者内容转为 Obsidian 知识库。
- 为团队建立某一领域的认知地图和方法论库。
- 将视频、播客、访谈或课程内容沉淀成可复用 Agent Skill 或内部 SOP。

## English README

This skill automates cognition and methodology distillation from creator content. It accepts a source URL, lists content items, downloads subtitles or audio, transcribes audio with faster-whisper, and uses Claude or Gemini to extract structured cognitions, methodologies, frameworks, representative quotes, and actionable steps.

Bilibili creator spaces are included as the first built-in source adapter. The adapter pattern under `signal_weaver/sources/` can be extended to YouTube, podcast RSS, local transcripts, articles, and other sources.
""",
        encoding="utf-8",
    )
    return output_path

