"""Station pack storage.

A station pack is a folder ``packs/<slug>/``:

    station.json   metadata + ordered track list
    audio/         original audio files (our assets, safe to commit)
    icon.png       station image, 512x512 RGBA (generated from any picture)
"""
from __future__ import annotations

import json
import re
import shutil
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Iterable

from . import audio, images
from .config import FORMAT, PACKS_DIR

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".wma", ".aiff", ".aif"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
PALETTE = ["#ff3d81", "#2ee6d6", "#ffb020", "#8b5cf6", "#34d399", "#f97316", "#60a5fa", "#f43f5e"]

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_BAD_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_LOCK = threading.RLock()

_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


class StoreError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _translit(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch in _TRANSLIT:
            out.append(_TRANSLIT[ch])
        else:
            out.append(ch)
    return "".join(out)


def slugify(name: str) -> str:
    s = _translit(name)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return (s[:40].strip("-")) or "station"


def safe_filename(name: str) -> str:
    """Make a single path component safe for Windows and git (keeps unicode letters)."""
    name = name.replace("\\", "/").split("/")[-1]
    name = _BAD_NAME_CHARS.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    if len(name) > 120:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 110] + dot + ext[:8]) if dot else name[:120]
    return name or "file"


def safe_station_dir(name: str) -> str:
    """Folder name for the station inside VODKA\\custom-radios (also the in-game station name)."""
    name = _BAD_NAME_CHARS.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    return name[:64].strip() or "Station"


def _validate_slug(slug: str) -> str:
    if not isinstance(slug, str) or not _SLUG_RE.match(slug):
        raise StoreError("Некорректный идентификатор станции", 400)
    return slug


def station_dir(slug: str) -> Path:
    return PACKS_DIR / _validate_slug(slug)


def _station_json(slug: str) -> Path:
    return station_dir(slug) / "station.json"


def _load(slug: str) -> dict:
    path = _station_json(slug)
    if not path.exists():
        raise StoreError(f"Станция «{slug}» не найдена", 404)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StoreError(f"Не удалось прочитать station.json станции «{slug}»: {exc}", 500) from exc
    data.setdefault("tracks", [])
    data.setdefault("icon", None)
    data.setdefault("icon_version", 0)
    return data


def _save(station: dict) -> None:
    station["updated"] = _now_iso()
    path = _station_json(station["slug"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(station, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _public(station: dict) -> dict:
    st = dict(station)
    st["icon_url"] = f"/api/stations/{st['slug']}/icon?v={st.get('icon_version', 0)}" if st.get("icon") else None
    tracks = st.get("tracks") or []
    st["track_count"] = len(tracks)
    st["total_duration"] = round(sum(float(t.get("duration") or 0) for t in tracks), 2)
    st["station_dir_name"] = safe_station_dir(st.get("name") or st["slug"])
    return st


def _summary(station: dict) -> dict:
    pub = _public(station)
    return {
        "slug": pub["slug"],
        "name": pub["name"],
        "tagline": pub.get("tagline", ""),
        "color": pub.get("color") or PALETTE[0],
        "icon_url": pub["icon_url"],
        "track_count": pub["track_count"],
        "total_duration": pub["total_duration"],
        "updated": pub.get("updated"),
        "last_build": pub.get("last_build"),
    }


def _check_text(value, field: str, limit: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise StoreError(f"Поле «{field}» должно быть строкой", 400)
    value = value.replace("\r\n", "\n").strip()
    if len(value) > limit:
        raise StoreError(f"Поле «{field}» слишком длинное (максимум {limit} символов)", 400)
    return value


# --------------------------------------------------------------------------- stations

def list_stations() -> list[dict]:
    with _LOCK:
        if not PACKS_DIR.exists():
            return []
        items = []
        for d in sorted(PACKS_DIR.iterdir(), key=lambda p: p.name.lower()):
            if d.is_dir() and (d / "station.json").exists() and _SLUG_RE.match(d.name):
                try:
                    items.append(_summary(_load(d.name)))
                except StoreError:
                    continue
        items.sort(key=lambda s: s.get("updated") or "", reverse=False)
        return items


def get_station(slug: str) -> dict:
    with _LOCK:
        return _public(_load(slug))


def create_station(name: str, tagline: str = "", description: str = "", genre: str = "", color: str | None = None) -> dict:
    name = _check_text(name, "Название", 48)
    if not name:
        raise StoreError("Укажите название станции", 400)
    tagline = _check_text(tagline, "Слоган", 120)
    description = _check_text(description, "Описание", 1000)
    genre = _check_text(genre, "Жанр", 60)
    if color is None or color == "":
        color = PALETTE[0]
    if not isinstance(color, str) or not _COLOR_RE.match(color):
        raise StoreError("Цвет должен быть в формате #rrggbb", 400)

    with _LOCK:
        PACKS_DIR.mkdir(parents=True, exist_ok=True)
        base = slugify(name)
        slug = base
        n = 2
        while (PACKS_DIR / slug).exists():
            slug = f"{base}-{n}"
            n += 1
        station = {
            "format": FORMAT,
            "slug": slug,
            "name": name,
            "tagline": tagline,
            "description": description,
            "genre": genre,
            "color": color.lower(),
            "icon": None,
            "icon_version": 0,
            "tracks": [],
            "created": _now_iso(),
            "updated": _now_iso(),
            "last_build": None,
        }
        (PACKS_DIR / slug / "audio").mkdir(parents=True, exist_ok=True)
        _save(station)
        return _public(station)


def update_station(slug: str, fields: dict) -> dict:
    with _LOCK:
        st = _load(slug)
        if "name" in fields:
            name = _check_text(fields["name"], "Название", 48)
            if not name:
                raise StoreError("Название станции не может быть пустым", 400)
            st["name"] = name
        if "tagline" in fields:
            st["tagline"] = _check_text(fields["tagline"], "Слоган", 120)
        if "description" in fields:
            st["description"] = _check_text(fields["description"], "Описание", 1000)
        if "genre" in fields:
            st["genre"] = _check_text(fields["genre"], "Жанр", 60)
        if "color" in fields:
            color = fields["color"]
            if not isinstance(color, str) or not _COLOR_RE.match(color):
                raise StoreError("Цвет должен быть в формате #rrggbb", 400)
            st["color"] = color.lower()
        _save(st)
        return _public(st)


def delete_station(slug: str) -> None:
    with _LOCK:
        d = station_dir(slug)
        if not (d / "station.json").exists():
            raise StoreError(f"Станция «{slug}» не найдена", 404)
        shutil.rmtree(d)


# --------------------------------------------------------------------------- tracks

def track_path(station: dict, track: dict) -> Path:
    base = (station_dir(station["slug"]) / track["file"]).resolve()
    root = station_dir(station["slug"]).resolve()
    if root not in base.parents:
        raise StoreError("Некорректный путь трека", 400)
    return base


def _find_track(station: dict, track_id: str) -> tuple[int, dict]:
    for i, t in enumerate(station.get("tracks") or []):
        if t.get("id") == track_id:
            return i, t
    raise StoreError("Трек не найден", 404)


def _clean_title_from_filename(filename: str) -> str:
    stem = Path(filename).stem.replace("_", " ").strip()
    stem = re.sub(r"^\d{1,3}\s*[-.)\]]\s*", "", stem)
    return stem.strip() or "Без названия"


def add_track(slug: str, filename: str, stream: BinaryIO, length: int) -> dict:
    original = Path(filename or "track").name
    ext = Path(original).suffix.lower()
    if ext not in AUDIO_EXTS:
        raise StoreError(f"Формат {ext or 'без расширения'} не поддерживается. Можно: {', '.join(sorted(AUDIO_EXTS))}", 400)
    if length <= 0:
        raise StoreError("Пустой файл", 400)

    with _LOCK:
        st = _load(slug)
        audio_dir = station_dir(slug) / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        tid = "t" + uuid.uuid4().hex[:10]
        tmp = audio_dir / f".upload-{tid}.tmp"
        try:
            with open(tmp, "wb") as out:
                remaining = length
                while remaining > 0:
                    chunk = stream.read(min(1 << 16, remaining))
                    if not chunk:
                        break
                    out.write(chunk)
                    remaining -= len(chunk)
            if remaining > 0:
                raise StoreError("Файл загрузился не полностью", 400)
            try:
                info = audio.probe(tmp)
            except audio.AudioError as exc:
                raise StoreError(f"Не удалось прочитать аудио «{original}»: {exc}", 400) from exc
            final = audio_dir / safe_filename(f"{tid} - {Path(original).stem}{ext}")
            tmp.replace(final)
        finally:
            if tmp.exists():
                tmp.unlink(missing_ok=True)

        track = {
            "id": tid,
            "file": f"audio/{final.name}",
            "original_name": original,
            "title": info.get("title") or _clean_title_from_filename(original),
            "artist": info.get("artist") or "",
            "duration": info.get("duration") or 0,
            "size": final.stat().st_size,
            "codec": info.get("codec") or "",
            "added": _now_iso(),
        }
        st.setdefault("tracks", []).append(track)
        st["last_build"] = None
        _save(st)
        return track


def update_track(slug: str, track_id: str, fields: dict) -> dict:
    with _LOCK:
        st = _load(slug)
        _, track = _find_track(st, track_id)
        if "title" in fields:
            title = _check_text(fields["title"], "Название трека", 120)
            track["title"] = title or _clean_title_from_filename(track.get("original_name") or "track")
        if "artist" in fields:
            track["artist"] = _check_text(fields["artist"], "Исполнитель", 120)
        st["last_build"] = None
        _save(st)
        return track


def delete_track(slug: str, track_id: str) -> None:
    with _LOCK:
        st = _load(slug)
        idx, track = _find_track(st, track_id)
        path = track_path(st, track)
        path.unlink(missing_ok=True)
        del st["tracks"][idx]
        st["last_build"] = None
        _save(st)


def reorder_tracks(slug: str, ids: Iterable[str]) -> dict:
    ids = list(ids or [])
    with _LOCK:
        st = _load(slug)
        tracks = st.get("tracks") or []
        by_id = {t["id"]: t for t in tracks}
        if len(ids) != len(tracks) or set(ids) != set(by_id):
            raise StoreError("Порядок треков не совпадает с текущим списком", 400)
        st["tracks"] = [by_id[i] for i in ids]
        st["last_build"] = None
        _save(st)
        return _public(st)


# --------------------------------------------------------------------------- icon

def icon_path(slug: str) -> Path:
    p = station_dir(slug) / "icon.png"
    if not p.exists():
        raise StoreError("У станции нет картинки", 404)
    return p


def set_icon(slug: str, filename: str, stream: BinaryIO, length: int) -> dict:
    original = Path(filename or "icon.png").name
    ext = Path(original).suffix.lower()
    if ext not in IMAGE_EXTS:
        raise StoreError(f"Формат {ext or 'без расширения'} не подходит для картинки. Можно: PNG, JPG, WEBP, BMP, GIF", 400)
    if length <= 0:
        raise StoreError("Пустой файл", 400)
    with _LOCK:
        st = _load(slug)
        d = station_dir(slug)
        tmp = d / f".icon-upload{ext}"
        try:
            with open(tmp, "wb") as out:
                remaining = length
                while remaining > 0:
                    chunk = stream.read(min(1 << 16, remaining))
                    if not chunk:
                        break
                    out.write(chunk)
                    remaining -= len(chunk)
            if remaining > 0:
                raise StoreError("Файл загрузился не полностью", 400)
            try:
                images.make_icon(tmp, d / "icon.png", 512)
            except images.ImageError as exc:
                raise StoreError(str(exc), 400) from exc
        finally:
            tmp.unlink(missing_ok=True)
        st["icon"] = "icon.png"
        st["icon_version"] = int(time.time())
        st["last_build"] = None
        _save(st)
        return _public(st)


def delete_icon(slug: str) -> dict:
    with _LOCK:
        st = _load(slug)
        (station_dir(slug) / "icon.png").unlink(missing_ok=True)
        st["icon"] = None
        st["icon_version"] = int(time.time())
        st["last_build"] = None
        _save(st)
        return _public(st)
