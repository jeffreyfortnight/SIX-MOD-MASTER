"""Konchelga Radio Studio — local HTTP server (stdlib only).

Serves the web UI from ./web and a small JSON API for stations, tracks, icon, build and install.
Binds to 127.0.0.1 only.
"""
from __future__ import annotations

import importlib.util
import json
import mimetypes
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from core import builder, store
from core.config import DIST_DIR, MOD_DIR, WEB_DIR

# runtime/install.py lives one level above studio/ and is loaded under a unique module name.
_RUNTIME_PATH = MOD_DIR / "runtime" / "install.py"
_spec = importlib.util.spec_from_file_location("konchelga_runtime_install", _RUNTIME_PATH)
runtime_install = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
assert _spec and _spec.loader
_spec.loader.exec_module(runtime_install)  # type: ignore[union-attr]

STATIC_MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".json": "application/json; charset=utf-8",
    ".woff2": "font/woff2",
}
AUDIO_MIME = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".wma": "audio/x-ms-wma",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
}


class StudioHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "KonchelgaStudio/1.0"

    # ------------------------------------------------------------------ plumbing

    def log_message(self, fmt, *args):  # keep the console quiet unless asked
        if os.environ.get("KONCHELGA_VERBOSE"):
            sys.stderr.write("[studio] %s - %s\n" % (self.address_string(), fmt % args))

    def parse_request(self):
        self._body_consumed = False
        return super().parse_request()

    def _drain_body(self):
        """Consume any unread request body so HTTP/1.1 keep-alive stays in sync."""
        if getattr(self, "_body_consumed", False):
            return
        self._body_consumed = True
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        remaining = min(max(n, 0), 64 * 1024 * 1024)
        while remaining > 0:
            chunk = self.rfile.read(min(1 << 16, remaining))
            if not chunk:
                break
            remaining -= len(chunk)

    def _send(self, status: int, body: bytes, ctype: str = "application/json; charset=utf-8", extra: dict | None = None):
        self._drain_body()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def _json(self, obj, status: int = 200):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _err(self, message: str, status: int = 400):
        self._json({"ok": False, "error": message}, status)

    def _content_length(self) -> int:
        raw = self.headers.get("Content-Length")
        if raw is None:
            return 0
        try:
            return int(raw)
        except ValueError:
            return -1

    def _read_json(self) -> dict:
        n = self._content_length()
        if n < 0 or n > 1_000_000:
            raise store.StoreError("Слишком большой или некорректный запрос", 413)
        raw = self.rfile.read(n) if n else b""
        self._body_consumed = True
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise store.StoreError("Некорректный JSON в запросе", 400) from exc
        if not isinstance(data, dict):
            raise store.StoreError("Ожидался JSON-объект", 400)
        return data

    def _parts(self):
        split = urlsplit(self.path)
        segs = [unquote(s) for s in split.path.split("/") if s]
        query = parse_qs(split.query)
        return segs, query

    @staticmethod
    def _q(query: dict, key: str, default: str = "") -> str:
        vals = query.get(key)
        return vals[0] if vals else default

    # ------------------------------------------------------------------ static

    def _serve_static(self, name: str, cache: str = "no-cache"):
        base = WEB_DIR.resolve()
        target = (base / name).resolve()
        if base not in target.parents and target != base:
            return self._err("Нет такого файла", 404)
        if not target.is_file():
            return self._err("Нет такого файла", 404)
        ctype = STATIC_MIME.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    # ------------------------------------------------------------------ audio stream

    def _stream_file(self, path: Path):
        ctype = AUDIO_MIME.get(path.suffix.lower(), "application/octet-stream")
        size = path.stat().st_size
        start, end = 0, size - 1
        status = 200
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            spec = rng[6:].split(",")[0].strip()
            a, _, b = spec.partition("-")
            try:
                if a == "":
                    start = max(size - int(b), 0)
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
            except ValueError:
                start, end = 0, size - 1
            if start > end or start >= size or start < 0:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(1 << 16, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                remaining -= len(chunk)

    # ------------------------------------------------------------------ GET

    def do_GET(self):
        try:
            segs, query = self._parts()
            if not segs or segs == ["index.html"]:
                return self._serve_static("index.html")
            if segs[0] == "static" and len(segs) == 2:
                return self._serve_static(segs[1])
            if segs[0] == "favicon.ico":
                return self._serve_static("favicon.svg", cache="public, max-age=86400")
            if segs[0] != "api":
                return self._err("Не найдено", 404)

            rest = segs[1:]
            if rest == ["state"]:
                return self._json({
                    "ok": True,
                    "stations": store.list_stations(),
                    "runtime": runtime_install.runtime_status(),
                })
            if rest == ["runtime"]:
                return self._json({"ok": True, **runtime_install.runtime_status()})
            if len(rest) >= 2 and rest[0] == "stations":
                slug = rest[1]
                if len(rest) == 2:
                    return self._json({"ok": True, "station": store.get_station(slug)})
                action = rest[2]
                if action == "icon" and len(rest) == 3:
                    path = store.icon_path(slug)
                    data = path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=31536000")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if action == "download" and len(rest) == 3:
                    st = store.get_station(slug)
                    build = st.get("last_build") or {}
                    zpath = Path(build.get("zip") or "")
                    if not zpath.is_file():
                        return self._err("Пакет ещё не собран", 404)
                    data = zpath.read_bytes()
                    fname = f"{slug}.konchelga.zip"
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if action == "tracks" and len(rest) == 5 and rest[4] == "audio":
                    st = store._load(slug)
                    _, track = store._find_track(st, rest[3])
                    path = store.track_path(st, track)
                    if not path.is_file():
                        return self._err("Файл трека не найден", 404)
                    return self._stream_file(path)
            return self._err("Не найдено", 404)
        except store.StoreError as exc:
            return self._err(str(exc), exc.status)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            return self._err(f"Внутренняя ошибка: {exc}", 500)

    do_HEAD = do_GET

    # ------------------------------------------------------------------ POST

    def do_POST(self):
        try:
            segs, query = self._parts()
            if segs[:1] != ["api"]:
                return self._err("Не найдено", 404)
            rest = segs[1:]

            if rest == ["stations"]:
                body = self._read_json()
                station = store.create_station(
                    body.get("name", ""),
                    tagline=body.get("tagline", ""),
                    description=body.get("description", ""),
                    genre=body.get("genre", ""),
                    color=body.get("color"),
                )
                return self._json({"ok": True, "station": station}, 201)

            if rest == ["open-folder"]:
                body = self._read_json()
                which = body.get("which", "packs")
                from core.config import PACKS_DIR
                targets = {"packs": PACKS_DIR, "dist": DIST_DIR, "vodka": runtime_install.find_vodka_dir()}
                target = targets.get(which)
                if target is None or not Path(target).is_dir():
                    return self._err("Папка не найдена", 404)
                if os.name == "nt":
                    os.startfile(str(target))  # type: ignore[attr-defined]
                return self._json({"ok": True, "path": str(target)})

            if len(rest) >= 3 and rest[0] == "stations":
                slug = rest[1]
                action = rest[2]

                if action == "tracks" and len(rest) == 3:
                    filename = self._q(query, "filename") or unquote(self.headers.get("X-Filename") or "track")
                    length = self._content_length()
                    if length <= 0:
                        return self._err("Пустой файл или не указан Content-Length", 400)
                    if length > 1024 ** 3:
                        return self._err("Файл больше 1 ГБ — не поддерживается", 413)
                    track = store.add_track(slug, filename, self.rfile, length)
                    self._body_consumed = True
                    return self._json({"ok": True, "track": track, "station": store.get_station(slug)})

                if action == "icon" and len(rest) == 3:
                    filename = self._q(query, "filename") or "icon.png"
                    length = self._content_length()
                    if length <= 0:
                        return self._err("Пустой файл", 400)
                    if length > 32 * 1024 * 1024:
                        return self._err("Картинка больше 32 МБ", 413)
                    station = store.set_icon(slug, filename, self.rfile, length)
                    self._body_consumed = True
                    return self._json({"ok": True, "station": station})

                if action == "order" and len(rest) == 3:
                    body = self._read_json()
                    station = store.reorder_tracks(slug, body.get("ids") or [])
                    return self._json({"ok": True, "station": station})

                if action == "build" and len(rest) == 3:
                    body = self._read_json()
                    fmt = body.get("format") or "ogg"
                    result = builder.build_station(slug, fmt)
                    return self._json({"ok": True, "build": result, "station": store.get_station(slug)})

                if action == "install" and len(rest) == 3:
                    st = store.get_station(slug)
                    build = st.get("last_build") or {}
                    dist_dir = DIST_DIR / slug
                    built = False
                    if not build or not (dist_dir / "bbc-custom-radio").is_dir():
                        result = builder.build_station(slug, "ogg")
                        built = True
                    else:
                        result = build
                    try:
                        inst = runtime_install.install_pack(dist_dir)
                    except runtime_install.InstallError as exc:
                        raise store.StoreError(str(exc), 400) from exc
                    return self._json({"ok": True, "install": inst, "built_first": built, "station": store.get_station(slug)})

                if action == "uninstall" and len(rest) == 3:
                    st = store.get_station(slug)
                    try:
                        res = runtime_install.uninstall_station(st["station_dir_name"])
                    except runtime_install.InstallError as exc:
                        raise store.StoreError(str(exc), 400) from exc
                    return self._json({"ok": True, "uninstall": res})

            return self._err("Не найдено", 404)
        except store.StoreError as exc:
            return self._err(str(exc), exc.status)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            return self._err(f"Внутренняя ошибка: {exc}", 500)

    # ------------------------------------------------------------------ PATCH

    def do_PATCH(self):
        try:
            segs, _ = self._parts()
            if segs[:1] != ["api"] or len(segs) < 3 or segs[1] != "stations":
                return self._err("Не найдено", 404)
            slug = segs[2]
            if len(segs) == 3:
                body = self._read_json()
                return self._json({"ok": True, "station": store.update_station(slug, body)})
            if len(segs) == 5 and segs[3] == "tracks":
                body = self._read_json()
                track = store.update_track(slug, segs[4], body)
                return self._json({"ok": True, "track": track, "station": store.get_station(slug)})
            return self._err("Не найдено", 404)
        except store.StoreError as exc:
            return self._err(str(exc), exc.status)
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            return self._err(f"Внутренняя ошибка: {exc}", 500)

    # ------------------------------------------------------------------ DELETE

    def do_DELETE(self):
        try:
            segs, _ = self._parts()
            if segs[:1] != ["api"] or len(segs) < 3 or segs[1] != "stations":
                return self._err("Не найдено", 404)
            slug = segs[2]
            if len(segs) == 3:
                store.delete_station(slug)
                return self._json({"ok": True})
            if len(segs) == 4 and segs[3] == "icon":
                return self._json({"ok": True, "station": store.delete_icon(slug)})
            if len(segs) == 5 and segs[3] == "tracks":
                store.delete_track(slug, segs[4])
                return self._json({"ok": True, "station": store.get_station(slug)})
            return self._err("Не найдено", 404)
        except store.StoreError as exc:
            return self._err(str(exc), exc.status)
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            return self._err(f"Внутренняя ошибка: {exc}", 500)


def make_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer((host, port), StudioHandler)
    httpd.daemon_threads = True
    return httpd
