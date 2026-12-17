"""Build a station pack into dist/: game-ready audio, manifest, playlist, zip, runtime layouts."""
from __future__ import annotations

import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from . import audio, store
from .config import DIST_DIR, FORMAT

_EXT = {"ogg": ".ogg", "opus": ".opus", "mp3": ".mp3"}
_FORMAT_LABEL = {"ogg": "Ogg Vorbis 48 kHz stereo", "opus": "Ogg Opus 48 kHz stereo", "mp3": "MP3 48 kHz stereo"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _fmt_duration(seconds: float) -> str:
    seconds = int(round(seconds or 0))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _human_size(n: int) -> str:
    x = float(n)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if x < 1024 or unit == "ГБ":
            return f"{x:.1f} {unit}" if unit != "Б" else f"{int(x)} Б"
        x /= 1024
    return f"{n} Б"


def _write_text(path: Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def build_station(slug: str, fmt: str = "ogg") -> dict:
    if fmt not in _EXT:
        raise store.StoreError(f"Формат сборки «{fmt}» не поддерживается (ogg, opus, mp3)", 400)

    with store._LOCK:
        st = store._load(slug)
        tracks = list(st.get("tracks") or [])
        if not tracks:
            raise store.StoreError("В станции пока нет треков — перетащите музыку перед сборкой", 400)

        pack_dir = store.station_dir(slug)
        out = DIST_DIR / slug
        if out.exists():
            shutil.rmtree(out)
        (out / "audio").mkdir(parents=True, exist_ok=True)

        station_dir_name = store.safe_station_dir(st["name"])
        bbc_dir = out / "bbc-custom-radio" / station_dir_name
        bbc_dir.mkdir(parents=True, exist_ok=True)

        manifest_tracks: list[dict] = []
        m3u_lines = ["#EXTM3U"]
        warnings: list[str] = []
        total_duration = 0.0

        for i, t in enumerate(tracks, 1):
            src = store.track_path(st, t)
            if not src.exists():
                raise store.StoreError(f"Файл трека не найден: {t.get('file')}", 500)
            title = (t.get("title") or Path(t["file"]).stem).strip()
            artist = (t.get("artist") or "").strip()
            base = f"{i:02d} - " + (f"{artist} - {title}" if artist else title)
            name = store.safe_filename(base) + _EXT[fmt]
            dst = out / "audio" / name
            try:
                audio.transcode(src, dst, fmt)
            except audio.AudioError as exc:
                raise store.StoreError(f"Не удалось сконвертировать «{title}»: {exc}", 500) from exc
            shutil.copy2(dst, bbc_dir / name)
            dur = float(t.get("duration") or 0)
            total_duration += dur
            manifest_tracks.append({
                "index": i,
                "title": title,
                "artist": artist,
                "duration": round(dur, 2),
                "file": f"audio/{name}",
            })
            m3u_lines.append(f"#EXTINF:{int(round(dur))},{artist + ' - ' if artist else ''}{title}")
            m3u_lines.append(f"audio/{name}")
            if not artist:
                warnings.append(f"Трек «{title}» без исполнителя — в плейлисте будет только название.")

        has_icon = bool(st.get("icon")) and (pack_dir / "icon.png").exists()
        if has_icon:
            shutil.copy2(pack_dir / "icon.png", out / "icon.png")
            shutil.copy2(pack_dir / "icon.png", bbc_dir / "icon.png")
        else:
            warnings.append("У станции нет картинки — в игре будет стандартная иконка.")

        if station_dir_name != st["name"]:
            warnings.append(
                f"Имя папки станции: «{station_dir_name}» (в названии были символы, недопустимые в имени папки Windows)."
            )

        _write_text(out / "playlist.m3u8", "\n".join(m3u_lines) + "\n")

        manifest = {
            "format": FORMAT,
            "built_at": _now_iso(),
            "audio_format": fmt,
            "audio_format_label": _FORMAT_LABEL[fmt],
            "station": {
                "slug": st["slug"],
                "name": st["name"],
                "tagline": st.get("tagline", ""),
                "description": st.get("description", ""),
                "genre": st.get("genre", ""),
                "color": st.get("color", ""),
                "icon": "icon.png" if has_icon else None,
            },
            "tracks": manifest_tracks,
            "playlist": "playlist.m3u8",
            "runtime": {
                "bbc_custom_radio": {
                    "dir": f"bbc-custom-radio/{station_dir_name}",
                    "note": "Плоская папка: аудио + icon.png. Копируется в <VODKA>/custom-radios/<Станция>/",
                }
            },
        }
        _write_text(out / "konchelga-radio.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        readme = _build_readme(st, manifest, has_icon, station_dir_name, fmt)
        _write_text(out / "README.txt", readme)

        # zip (contents of out/ at archive root)
        zip_path = DIST_DIR / f"{slug}.konchelga.zip"
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in sorted(out.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(out).as_posix())

        size_bytes = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
        build_info = {
            "at": manifest["built_at"],
            "format": fmt,
            "tracks": len(manifest_tracks),
            "duration": round(total_duration, 2),
            "size_bytes": size_bytes,
            "dir": str(out),
            "zip": str(zip_path),
            "zip_name": zip_path.name,
            "bbc_dir": f"bbc-custom-radio/{station_dir_name}",
            "station_dir_name": station_dir_name,
            "warnings": warnings,
        }
        st["last_build"] = build_info
        store._save(st)

    result = dict(build_info)
    result["slug"] = slug
    result["ok"] = True
    return result


def _build_readme(st: dict, manifest: dict, has_icon: bool, station_dir_name: str, fmt: str) -> str:
    lines = [
        f"KONCHELGA RADIO — пакет станции «{st['name']}»",
        "=" * 60,
        "",
        f"Собрано: {manifest['built_at']}",
        f"Формат аудио: {_FORMAT_LABEL[fmt]}",
        f"Треков: {len(manifest['tracks'])}",
        "",
        "ЧТО ВНУТРИ",
        "  konchelga-radio.json   манифест пакета (станция, треки, файлы)",
        "  audio/                 аудио, готовое для игры, в нужном порядке",
        "  playlist.m3u8          плейлист для VLC / любого плеера",
        f"  icon.png               картинка станции{' (512x512)' if has_icon else ' — ОТСУТСТВУЕТ'}",
        "  bbc-custom-radio/      готовая раскладка для рантайма Custom Radio (bbc-mods)",
        "",
        "ТРЕКИ",
    ]
    for t in manifest["tracks"]:
        artist = (t["artist"] + " — ") if t["artist"] else ""
        lines.append(f"  {t['index']:02d}. {artist}{t['title']}  [{_fmt_duration(t['duration'])}]")
    lines += [
        "",
        "КАК ПОСЛУШАТЬ СЕЙЧАС",
        "  Откройте playlist.m3u8 в VLC (или любом плеере, понимающем M3U8).",
        "",
        "КАК ПОСТАВИТЬ В ИГРУ",
        "  1) Проще всего — кнопка «Установить в игру» в студии Konchelga Radio.",
        "  2) Вручную: скопируйте папку",
        f"       bbc-custom-radio\\{station_dir_name}\\",
        "     в",
        "       C:\\unreal_project\\VODKA\\custom-radios\\",
        f"     чтобы получилось  C:\\unreal_project\\VODKA\\custom-radios\\{station_dir_name}\\",
        "     (внутри — аудиофайлы и icon.png, без вложенных папок).",
        "",
        "  ВАЖНО: чтобы станция зазвучала в игре, в VODKA должен быть установлен",
        "  рантайм Custom Radio (сторонний мод bbc-mods) — он читает папки из",
        "  custom-radios\\ и добавляет станции в радиоколесо игры.",
        "  Собственный рантайм Konchelga Radio (konchelga_radio.dll) — в разработке.",
        "",
    ]
    return "\n".join(lines)
