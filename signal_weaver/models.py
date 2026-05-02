from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    id: str
    title: str
    url: str
    creator: str | None = None
    platform: str | None = None
    published_at: str | None = None
    duration: float | None = None
    description: str | None = None
    webpage_url: str | None = None


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class Transcript(BaseModel):
    item_id: str
    title: str
    source: Literal["subtitle", "whisper", "manual", "mock"]
    language: str | None = None
    segments: list[TranscriptSegment] = Field(default_factory=list)
    text: str = ""


class KnowledgeExtract(BaseModel):
    item_id: str
    title: str
    creator: str | None = None
    platform: str | None = None
    summary_zh: str = ""
    summary_en: str = ""
    core_cognitions: list[str] = Field(default_factory=list)
    methodologies: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    mental_models: list[str] = Field(default_factory=list)
    actionable_steps: list[str] = Field(default_factory=list)
    representative_quotes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    source_url: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    raw: dict[str, Any] = Field(default_factory=dict)

