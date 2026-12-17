"""ffmpeg / ffprobe helpers: probing, transcoding to game-friendly formats."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class AudioError(RuntimeError):
    pass


def _tool(name: str, env_var: str) -> str:
    override = os.environ.get(env_var)
    if override and Path(override).exists():
        return override
    found = shutil.which(name)
    if found:
        return found
    for cand in (Path(r"C:\ffmpeg\bin") / (name + ".exe"),):
        if cand.exists():
            return str(cand)
    raise AudioError(f"Не найден {name}. Установите ffmpeg и добавьте его в PATH (или задайте {env_var}).")


def ffmpeg() -> str:
    return _tool("ffmpeg", "KONCHELGA_FFMPEG")


def ffprobe() -> str:
    return _tool("ffprobe", "KONCHELGA_FFPROBE")


def run(cmd: list[str], timeout: int = 1800) -> subprocess.CompletedProcess:
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            creationflags=_CREATE_NO_WINDOW,
        )
    except FileNotFoundError as exc:
        raise AudioError(f"Не найден исполняемый файл: {cmd[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AudioError("ffmpeg не успел обработать файл (таймаут)") from exc
    if p.returncode != 0:
        lines = [ln for ln in p.stderr.decode("utf-8", "replace").strip().splitlines() if ln.strip()]
        raise AudioError(lines[-1] if lines else f"ffmpeg завершился с кодом {p.returncode}")
    return p


def probe(path: str | Path) -> dict:
    """Return duration + basic tags/codec info for an audio file."""
    cmd = [
        ffprobe(), "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    p = run(cmd, timeout=90)
    try:
        data = json.loads(p.stdout.decode("utf-8", "replace") or "{}")
    except json.JSONDecodeError:
        data = {}
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if astream is None:
        raise AudioError("В файле нет аудиодорожки")

    tags = {str(k).lower(): str(v) for k, v in (fmt.get("tags") or {}).items()}
    duration = 0.0
    for raw in (fmt.get("duration"), astream.get("duration")):
        try:
            duration = float(raw)
            break
        except (TypeError, ValueError):
            continue

    def _int(value) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    return {
        "duration": round(max(duration, 0.0), 2),
        "title": (tags.get("title") or "").strip(),
        "artist": (tags.get("artist") or tags.get("album_artist") or "").strip(),
        "album": (tags.get("album") or "").strip(),
        "codec": astream.get("codec_name") or "",
        "sample_rate": _int(astream.get("sample_rate")),
        "channels": _int(astream.get("channels")),
        "bit_rate": _int(fmt.get("bit_rate")),
    }


_CODECS = {
    # Ogg Vorbis: plays out of the box in the Custom Radio runtime (bbc-mods) and in browsers.
    "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
    # Ogg Opus: what GTA VI's own AWC music streams use (candidate for our native runtime).
    "opus": ["-c:a", "libopus", "-b:a", "160k"],
    "mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
}


def transcode(src: str | Path, dst: str | Path, fmt: str = "ogg") -> Path:
    if fmt not in _CODECS:
        raise AudioError(f"Неизвестный формат сборки: {fmt}")
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src), "-vn", "-ac", "2", "-ar", "48000",
        *_CODECS[fmt], str(dst),
    ]
    run(cmd)
    if not dst.exists() or dst.stat().st_size == 0:
        raise AudioError("ffmpeg не создал выходной файл")
    return dst
