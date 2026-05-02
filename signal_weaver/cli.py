from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import ensure_dirs, load_config
from .exporters import export_feishu_bitable, export_obsidian
from .llm import Distiller
from .models import SourceItem, Transcript, TranscriptSegment
from .skill_json import write_bilingual_readme, write_skill_json
from .sources.bilibili import download_assets as bilibili_download_assets
from .sources.bilibili import list_items as bilibili_list_items
from .transcribe import load_subtitle_transcript, save_transcript, transcribe_audio


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Signal Weaver: creator content cognition distillation")
    parser.add_argument("--config", default="config.example.yaml", help="Path to YAML config")
    parser.add_argument("--source", choices=["bilibili"], help="Override source adapter")
    parser.add_argument("--source-url", help="Override source URL")
    parser.add_argument("--max-items", type=int, help="Override number of content items")
    parser.add_argument("--provider", choices=["anthropic", "gemini", "mock"], help="Override LLM provider")
    parser.add_argument("--dry-run", action="store_true", help="Use mock item/transcript and no network/API calls")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config)
    ensure_dirs(config)

    source_cfg = config.setdefault("source", {})
    if args.source:
        source_cfg["type"] = args.source
    if args.source_url:
        source_cfg["url"] = args.source_url
    if args.max_items:
        source_cfg["max_items"] = args.max_items
    if args.provider:
        config.setdefault("llm", {})["provider"] = args.provider
    if args.dry_run:
        config.setdefault("llm", {})["provider"] = "mock"

    data_dir = Path(config["project"].get("data_dir", "./data"))
    output_dir = Path(config["project"].get("output_dir", "./output"))
    output_dir.mkdir(parents=True, exist_ok=True)

    items = _mock_items(config) if args.dry_run else _list_source_items(config)
    (output_dir / "items.json").write_text(
        json.dumps([item.model_dump() for item in items], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    distiller = Distiller(config["llm"].get("provider", "mock"), config.get("llm", {}))
    extracts = []
    for item in items:
        transcript = _mock_transcript(item) if args.dry_run else _get_transcript(item, config, data_dir)
        save_transcript(transcript, data_dir)
        extract = distiller.distill(
            item=item,
            transcript=transcript,
            creator=config.get("distillation", {}).get("creator", item.creator or "unknown-creator"),
            domain=config.get("distillation", {}).get("domain", "knowledge and methodology"),
        )
        extracts.append(extract)
        if config.get("export", {}).get("obsidian", {}).get("enabled"):
            obsidian = config["export"]["obsidian"]
            export_obsidian(extract, obsidian.get("vault_path", "./obsidian-vault"), obsidian.get("folder", "SignalWeaver"))
        if config.get("export", {}).get("feishu", {}).get("enabled"):
            export_feishu_bitable(extract)

    extracts_path = output_dir / "extracts.json"
    extracts_path.write_text(
        json.dumps([extract.model_dump() for extract in extracts], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    skill_cfg = config.get("export", {}).get("skill", {})
    if skill_cfg.get("enabled", True):
        write_skill_json(skill_cfg.get("output_file", output_dir / "女娲.skill.json"), skill_cfg.get("name", "signal-weaver"), extracts)
        write_bilingual_readme(output_dir / "README.bilingual.md", skill_cfg.get("name", "signal-weaver"))

    print(f"Processed {len(extracts)} items")
    print(f"Wrote {extracts_path}")


def _list_source_items(config: dict) -> list[SourceItem]:
    source_cfg = config.get("source", {})
    source_type = source_cfg.get("type", "bilibili")
    if source_type == "bilibili":
        bilibili_cfg = config.get("bilibili", {})
        return bilibili_list_items(
            source_cfg["url"],
            int(source_cfg.get("max_items", 5)),
            bilibili_cfg.get("cookies_file") or None,
        )
    raise ValueError(f"Unsupported source adapter: {source_type}")


def _get_transcript(item: SourceItem, config: dict, data_dir: Path) -> Transcript:
    source_type = config.get("source", {}).get("type", "bilibili")
    if source_type != "bilibili":
        raise ValueError(f"Asset download is not implemented for source adapter: {source_type}")
    item_dir = bilibili_download_assets(
        item,
        data_dir=data_dir,
        cookies_file=config.get("bilibili", {}).get("cookies_file") or None,
        download_audio=bool(config.get("media", {}).get("download_audio", True)),
        download_subtitles=bool(config.get("media", {}).get("download_subtitles", True)),
        subtitle_languages=config.get("media", {}).get("subtitle_languages", ["zh-Hans", "zh-CN", "zh", "en"]),
    )
    transcript = load_subtitle_transcript(item, item_dir)
    if transcript:
        return transcript
    if not config.get("transcription", {}).get("enabled", True):
        raise RuntimeError(f"No subtitles found and transcription disabled for {item.id}")
    return transcribe_audio(
        item,
        item_dir,
        model_size=config.get("transcription", {}).get("model_size", "small"),
        language=config.get("transcription", {}).get("language", "zh"),
    )


def _mock_items(config: dict) -> list[SourceItem]:
    return [
        SourceItem(
            id="DEMO-SIGNAL-001",
            title="示例：如何把创作者内容蒸馏成可复用方法论",
            url=config.get("source", {}).get("url", "https://space.bilibili.com/example"),
            creator=config.get("distillation", {}).get("creator", "example-creator"),
            platform=config.get("source", {}).get("type", "bilibili"),
            webpage_url="https://www.bilibili.com/video/BV1DRYRUN001",
        )
    ]


def _mock_transcript(item: SourceItem) -> Transcript:
    segments = [
        TranscriptSegment(start=0, end=12, text="我们不是为了收藏信息，而是为了把信息变成可执行的方法。"),
        TranscriptSegment(start=12, end=28, text="一个好的认知蒸馏流程，应该先保留原始证据，再抽象成框架，最后变成行动清单。"),
        TranscriptSegment(start=28, end=45, text="如果没有复盘和入库，内容消费完以后很快就会损耗掉。"),
    ]
    return Transcript(item_id=item.id, title=item.title, source="mock", language="zh", segments=segments, text="\n".join(s.text for s in segments))


if __name__ == "__main__":
    main()

