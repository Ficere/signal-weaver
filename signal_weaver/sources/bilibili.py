from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from signal_weaver.models import SourceItem


SPACE_ID_RE = re.compile(r"space\.bilibili\.com/(\d+)")


def normalize_space_url(space_url: str) -> str:
    stripped = space_url.rstrip("/")
    if SPACE_ID_RE.search(stripped) and not stripped.endswith("/video"):
        return f"{stripped}/video"
    return stripped


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, capture_output=True)


def list_items(space_url: str, max_items: int, cookies_file: str | None = None) -> list[SourceItem]:
    normalized_url = normalize_space_url(space_url)
    command = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        f"--playlist-end={max_items}",
        normalized_url,
    ]
    if cookies_file:
        command[1:1] = ["--cookies", cookies_file]

    proc = _run(command)
    items: list[SourceItem] = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        item: dict[str, Any] = json.loads(line)
        item_id = item.get("id") or item.get("url") or item.get("webpage_url")
        url = item.get("url") or item.get("webpage_url") or f"https://www.bilibili.com/video/{item_id}"
        if url and not str(url).startswith("http"):
            url = f"https://www.bilibili.com/video/{url}"
        items.append(
            SourceItem(
                id=str(item_id),
                title=item.get("title") or str(item_id),
                url=str(url),
                creator=item.get("uploader"),
                platform="bilibili",
                published_at=item.get("upload_date"),
                duration=item.get("duration"),
                description=item.get("description"),
                webpage_url=item.get("webpage_url") or str(url),
            )
        )
    return items


def download_assets(
    item: SourceItem,
    data_dir: str | Path,
    cookies_file: str | None = None,
    download_audio: bool = True,
    download_subtitles: bool = True,
    subtitle_languages: list[str] | None = None,
) -> Path:
    item_dir = Path(data_dir) / "items" / item.id
    item_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(item_dir / "%(id)s.%(ext)s")

    command = ["yt-dlp", "--no-progress", "-o", output_template]
    if cookies_file:
        command.extend(["--cookies", cookies_file])
    if download_subtitles:
        langs = ",".join(subtitle_languages or ["zh-Hans", "zh-CN", "zh", "en"])
        command.extend(["--write-subs", "--write-auto-subs", "--sub-langs", langs, "--convert-subs", "srt"])
    if download_audio:
        command.extend(["-x", "--audio-format", "mp3"])
    else:
        command.append("--skip-download")
    command.append(item.url)
    _run(command)
    return item_dir

