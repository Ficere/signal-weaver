from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests

from .models import KnowledgeExtract


def _safe_filename(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in " -_." else "_" for ch in value).strip()[:120]


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- 暂无"


def export_obsidian(extract: KnowledgeExtract, vault_path: str | Path, folder: str) -> Path:
    target_dir = Path(vault_path) / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{_safe_filename(extract.title)}.md"
    body = f"""---
item_id: {extract.item_id}
creator: {extract.creator or ""}
platform: {extract.platform or ""}
source_url: {extract.source_url or ""}
confidence: {extract.confidence}
tags: {json.dumps(extract.tags, ensure_ascii=False)}
created_at: {extract.created_at}
---

# {extract.title}

来源：{extract.source_url or ""}

## 中文摘要

{extract.summary_zh}

## English Summary

{extract.summary_en}

## 核心认知

{_bullets(extract.core_cognitions)}

## 方法论

{_bullets(extract.methodologies)}

## 框架与模型

{_bullets(extract.frameworks + extract.mental_models)}

## 可执行步骤

{_bullets(extract.actionable_steps)}

## 代表性表达

{_bullets(extract.representative_quotes)}
"""
    path.write_text(body, encoding="utf-8")
    return path


def _feishu_tenant_access_token() -> str:
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    if not app_id or not app_secret:
        raise RuntimeError("FEISHU_APP_ID or FEISHU_APP_SECRET is missing.")
    response = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": app_id, "app_secret": app_secret},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(f"Feishu auth failed: {data}")
    return data["tenant_access_token"]


def export_feishu_bitable(extract: KnowledgeExtract) -> dict[str, Any]:
    app_token = os.getenv("FEISHU_APP_TOKEN")
    table_id = os.getenv("FEISHU_TABLE_ID")
    if not app_token or not table_id:
        raise RuntimeError("FEISHU_APP_TOKEN or FEISHU_TABLE_ID is missing.")
    token = _feishu_tenant_access_token()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"
    fields = {
        "Title": extract.title,
        "Creator": extract.creator or "",
        "Platform": extract.platform or "",
        "Source URL": extract.source_url or "",
        "Summary ZH": extract.summary_zh,
        "Summary EN": extract.summary_en,
        "Core Cognitions": "\n".join(extract.core_cognitions),
        "Methodologies": "\n".join(extract.methodologies),
        "Frameworks": "\n".join(extract.frameworks),
        "Actionable Steps": "\n".join(extract.actionable_steps),
        "Tags": ", ".join(extract.tags),
        "Confidence": extract.confidence,
    }
    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"fields": fields},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

