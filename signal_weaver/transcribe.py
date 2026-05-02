from __future__ import annotations

import re
from pathlib import Path

from .models import SourceItem, Transcript, TranscriptSegment


TIMESTAMP_RE = re.compile(r"^\d{2}:\d{2}:\d{2},\d{3}\s+-->\s+\d{2}:\d{2}:\d{2},\d{3}")


def _parse_srt_time(value: str) -> float:
    hours, minutes, rest = value.split(":")
    seconds, millis = rest.split(",")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000


def _parse_srt_block(block: list[str]) -> TranscriptSegment | None:
    time_line = next((line for line in block if TIMESTAMP_RE.match(line)), None)
    if not time_line:
        return None
    start_raw, end_raw = [part.strip() for part in time_line.split("-->")]
    text_lines = [line for line in block if not line.isdigit() and line != time_line]
    text = re.sub(r"<[^>]+>", "", " ".join(text_lines)).strip()
    if not text:
        return None
    return TranscriptSegment(start=_parse_srt_time(start_raw), end=_parse_srt_time(end_raw), text=text)


def _read_srt(path: Path) -> list[TranscriptSegment]:
    segments: list[TranscriptSegment] = []
    block: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped:
            if block:
                segment = _parse_srt_block(block)
                if segment:
                    segments.append(segment)
                block = []
            continue
        block.append(stripped)
    if block:
        segment = _parse_srt_block(block)
        if segment:
            segments.append(segment)
    return segments


def load_subtitle_transcript(item: SourceItem, item_dir: Path) -> Transcript | None:
    srt_files = sorted(item_dir.glob("*.srt"))
    if not srt_files:
        return None
    chosen = srt_files[0]
    segments = _read_srt(chosen)
    return Transcript(
        item_id=item.id,
        title=item.title,
        source="subtitle",
        language=chosen.suffixes[-2].lstrip(".") if len(chosen.suffixes) > 1 else None,
        segments=segments,
        text="\n".join(segment.text for segment in segments),
    )


def transcribe_audio(item: SourceItem, item_dir: Path, model_size: str, language: str | None = "zh") -> Transcript:
    audio_files = list(item_dir.glob("*.mp3")) + list(item_dir.glob("*.m4a")) + list(item_dir.glob("*.wav"))
    if not audio_files:
        raise FileNotFoundError(f"No audio file found for {item.id} in {item_dir}")

    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="auto", compute_type="auto")
    segments_iter, info = model.transcribe(str(audio_files[0]), language=language, vad_filter=True)
    segments = [
        TranscriptSegment(start=float(segment.start), end=float(segment.end), text=segment.text.strip())
        for segment in segments_iter
    ]
    return Transcript(
        item_id=item.id,
        title=item.title,
        source="whisper",
        language=getattr(info, "language", language),
        segments=segments,
        text="\n".join(segment.text for segment in segments),
    )


def transcript_cache_path(data_dir: str | Path, item_id: str) -> Path:
    path = Path(data_dir) / "transcripts"
    path.mkdir(parents=True, exist_ok=True)
    return path / f"{item_id}.json"


def save_transcript(transcript: Transcript, data_dir: str | Path) -> Path:
    path = transcript_cache_path(data_dir, transcript.item_id)
    path.write_text(transcript.model_dump_json(indent=2), encoding="utf-8")
    return path

