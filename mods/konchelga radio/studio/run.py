"""Konchelga Radio Studio launcher.

Starts the local server on 127.0.0.1 and opens the UI in an app-style browser window
(Edge/Chrome `--app=` if available, otherwise the default browser).

    python run.py [--port 8765] [--no-browser]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))


def _app_mode_browser() -> str | None:
    if os.name != "nt":
        return None
    candidates: list[str] = []
    for name in ("msedge.exe", "chrome.exe", "brave.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for p in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ):
        if Path(p).exists():
            candidates.append(p)
    return candidates[0] if candidates else None


def open_window(url: str) -> None:
    exe = _app_mode_browser()
    if exe:
        try:
            profile = Path(tempfile.gettempdir()) / "konchelga-radio-browser"
            profile.mkdir(parents=True, exist_ok=True)
            flags = 0x00000008 if os.name == "nt" else 0  # DETACHED_PROCESS
            subprocess.Popen(
                [
                    exe,
                    f"--app={url}",
                    "--window-size=1500,940",
                    f"--user-data-dir={profile}",
                    "--no-first-run",
                    "--no-default-browser-check",
                ],
                creationflags=flags,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except OSError:
            pass
    webbrowser.open(url)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Konchelga Radio Studio")
    ap.add_argument("--port", type=int, default=0, help="порт (по умолчанию свободный)")
    ap.add_argument("--no-browser", action="store_true", help="не открывать окно браузера")
    args = ap.parse_args(argv)

    from server import make_server

    try:
        httpd = make_server("127.0.0.1", args.port)
    except OSError as exc:
        if args.port:
            print(f"Порт {args.port} занят ({exc}), беру свободный.")
            httpd = make_server("127.0.0.1", 0)
        else:
            raise
    port = httpd.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    print(f"Konchelga Radio Studio: {url}")
    print("Закройте это окно или нажмите Ctrl+C, чтобы остановить студию.")
    if not args.no_browser:
        threading.Timer(0.4, lambda: open_window(url)).start()
    try:
        httpd.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nСтудия остановлена.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:
            pass
    raise SystemExit(main())
