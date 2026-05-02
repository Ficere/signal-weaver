# Signal Weaver

Signal Weaver is a creator-content distillation framework. It turns long-form creator content such as videos, podcasts, interviews, courses, and transcripts into structured knowledge assets: cognitions, methodologies, frameworks, representative quotes, action steps, Obsidian notes, Feishu Bitable records, and reusable `女娲.skill.json` artifacts.

Bilibili is included as the first source adapter and example workflow. The project is intentionally source-agnostic: add new adapters under `signal_weaver/sources/` for YouTube, podcasts, RSS feeds, local transcripts, articles, or internal recordings.

## Features

- Source adapter architecture. Bilibili is the first built-in adapter.
- Audio and subtitle download with optional cookies.
- Subtitle-first transcript extraction; fallback to `faster-whisper`.
- Claude and Gemini JSON distillation prompts.
- Obsidian Markdown export.
- Feishu Bitable API integration placeholders.
- `女娲.skill.json` artifact generation.
- Dry-run mode for validation without network or paid APIs.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cp config.example.yaml config.yaml
```

Edit `.env`:

```bash
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...
FEISHU_APP_ID=cli_...
FEISHU_APP_SECRET=...
FEISHU_APP_TOKEN=...
FEISHU_TABLE_ID=tbl_...
BILIBILI_COOKIES_FILE=./cookies.txt
```

## Run dry-run example

```bash
python -m signal_weaver.cli --config config.example.yaml --dry-run
```

This writes:

- `output/items.json`
- `data/transcripts/DEMO-SIGNAL-001.json`
- `output/extracts.json`
- `output/女娲.skill.json`
- `output/README.bilingual.md`
- `obsidian-vault/SignalWeaver/CreatorDistillation/*.md`

## Run the Bilibili adapter example

Bilibili is a source adapter, not the whole product. Replace the example URL with any Bilibili creator space URL:

```bash
python -m signal_weaver.cli \
  --config config.yaml \
  --source bilibili \
  --source-url "https://space.bilibili.com/3493269313098089" \
  --max-items 5 \
  --provider anthropic
```

For Gemini:

```bash
python -m signal_weaver.cli \
  --config config.yaml \
  --source bilibili \
  --source-url "https://space.bilibili.com/3493269313098089" \
  --max-items 5 \
  --provider gemini
```

After editable install:

```bash
pip install -e .
signal-weaver --config config.yaml --dry-run
```

## Add a new source adapter

Create a module under `signal_weaver/sources/` with two functions:

- `list_items(...) -> list[SourceItem]`
- `download_assets(...) -> Path`

Then route it in `signal_weaver/cli.py`. Keep platform-specific code isolated inside the adapter.

## Bilibili cookies

For more stable downloads, export browser cookies as Netscape `cookies.txt` and set:

```bash
BILIBILI_COOKIES_FILE=/absolute/path/to/cookies.txt
```

Then set `bilibili.cookies_file` in `config.yaml` to `${BILIBILI_COOKIES_FILE}`.

## Feishu Bitable fields

Create a Bitable table with these fields or adjust `exporters.py`:

- `Title`
- `Creator`
- `Platform`
- `Source URL`
- `Summary ZH`
- `Summary EN`
- `Core Cognitions`
- `Methodologies`
- `Frameworks`
- `Actionable Steps`
- `Tags`
- `Confidence`

Set `export.feishu.enabled: true` in `config.yaml` after filling Feishu credentials.

## Notes

- Do not hardcode API keys in scripts or committed config.
- Respect Bilibili terms, creator copyright, and member-only/private content restrictions.
- Review LLM-extracted claims before publishing or using them for business decisions.
