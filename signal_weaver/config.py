from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


ENV_PATTERN = re.compile(r"\$\{([^}]+)\}")


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        return ENV_PATTERN.sub(lambda match: os.getenv(match.group(1), ""), value)
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    if isinstance(value, dict):
        return {key: _expand_env(item) for key, item in value.items()}
    return value


def load_config(path: str | Path) -> dict[str, Any]:
    load_dotenv()
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    return _expand_env(raw)


def ensure_dirs(config: dict[str, Any]) -> None:
    for key in ("data_dir", "output_dir"):
        Path(config.get("project", {}).get(key, f"./{key}")).mkdir(parents=True, exist_ok=True)
    obsidian = config.get("export", {}).get("obsidian", {})
    if obsidian.get("enabled"):
        vault = Path(obsidian.get("vault_path", "./obsidian-vault"))
        folder = obsidian.get("folder", "SignalWeaver")
        (vault / folder).mkdir(parents=True, exist_ok=True)

