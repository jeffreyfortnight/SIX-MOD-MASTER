"""End-to-end smoke test for the Konchelga Radio Studio API (stdlib unittest).

Run:  python tests/test_api.py
Uses a temporary packs/dist/VODKA dir, so the real packs/ and the real VODKA are untouched.
Requires ffmpeg/ffprobe in PATH and Pillow (optional, falls back to ffmpeg for icons).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import struct
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import wave
import zipfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp(prefix="konchelga_test_"))
os.environ["KONCHELGA_PACKS_DIR"] = str(TMP / "packs")
os.environ["KONCHELGA_DIST_DIR"] = str(TMP / "dist")
os.environ["KONCHELGA_VODKA_DIR"] = str(TMP / "VODKA")
(TMP / "VODKA").mkdir(parents=True, exist_ok=True)
(TMP / "VODKA" / "vodka.exe").write_bytes(b"stub")
sys.path.insert(0, str(STUDIO))

import server  # noqa: E402


def make_wav(path: Path, seconds: float = 1.0, freq: float = 440.0, sr: int = 44100) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = b"".join(
            struct.pack("<h", int(11000 * math.sin(2 * math.pi * freq * i / sr)))
            for i in range(int(sr * seconds))
        )
        w.writeframes(frames)


def make_png(path: Path) -> None:
    from PIL import Image

    Image.new("RGBA", (300, 200), (255, 60, 130, 255)).save(path)


class StudioApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server.make_server("127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        cls.thread.start()
        cls.src = TMP / "src"
        cls.src.mkdir(exist_ok=True)
        make_wav(cls.src / "01 - My Song.wav", 1.0, 440.0)
        make_wav(cls.src / "Second_Track.wav", 1.5, 660.0)
        make_png(cls.src / "cover.png")
        cls.slug = "konchelga-fm"
        cls.track_ids: list[str] = []

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(TMP, ignore_errors=True)

    # -- helpers ---------------------------------------------------------

    def req(self, method: str, path: str, data: bytes | None = None, json_body=None, headers: dict | None = None):
        hdrs = dict(headers or {})
        body = data
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        r = urllib.request.Request(self.base + path, data=body, method=method, headers=hdrs)
        try:
            with urllib.request.urlopen(r, timeout=120) as resp:
                raw = resp.read()
                ctype = resp.headers.get("Content-Type", "")
                if "json" in ctype:
                    return resp.status, json.loads(raw.decode("utf-8")), dict(resp.headers)
                return resp.status, raw, dict(resp.headers)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw.decode("utf-8")), dict(e.headers)
            except Exception:
                return e.code, raw, dict(e.headers)

    # -- tests -----------------------------------------------------------

    def test_01_empty_state(self):
        status, data, _ = self.req("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["stations"], [])
        self.assertTrue(data["runtime"]["vodka_found"])
        self.assertFalse(data["runtime"]["runtime_present"])

    def test_02_create_station(self):
        status, data, _ = self.req("POST", "/api/stations", json_body={"name": "Кончелга FM"})
        self.assertEqual(status, 201, data)
        st = data["station"]
        self.assertEqual(st["slug"], "konchelga-fm")
        self.assertEqual(st["name"], "Кончелга FM")
        self.assertEqual(st["track_count"], 0)
        self.assertIsNone(st["icon_url"])
        # duplicate name gets a unique slug
        status, data2, _ = self.req("POST", "/api/stations", json_body={"name": "Кончелга FM"})
        self.assertEqual(status, 201)
        self.assertEqual(data2["station"]["slug"], "konchelga-fm-2")
        status, _, _ = self.req("DELETE", f"/api/stations/{data2['station']['slug']}")
        self.assertEqual(status, 200)
        # empty name rejected
        status, data3, _ = self.req("POST", "/api/stations", json_body={"name": "   "})
        self.assertEqual(status, 400)
        self.assertFalse(data3["ok"])

    def test_03_upload_track(self):
        raw = (self.src / "01 - My Song.wav").read_bytes()
        q = urllib.parse.quote("01 - My Song.wav")
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/tracks?filename={q}", data=raw,
                                   headers={"Content-Type": "application/octet-stream"})
        self.assertEqual(status, 200, data)
        t = data["track"]
        self.assertEqual(t["title"], "My Song")
        self.assertAlmostEqual(t["duration"], 1.0, delta=0.1)
        self.track_ids.append(t["id"])
        # second track with different extension + underscore name
        raw2 = (self.src / "Second_Track.wav").read_bytes()
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/tracks?filename=Second_Track.wav", data=raw2)
        self.assertEqual(status, 200, data)
        self.assertEqual(data["track"]["title"], "Second Track")
        self.track_ids.append(data["track"]["id"])
        self.assertEqual(data["station"]["track_count"], 2)
        # non-audio rejected
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/tracks?filename=notes.txt", data=b"hello")
        self.assertEqual(status, 400)
        self.assertFalse(data["ok"])
        # missing station
        status, _, _ = self.req("POST", "/api/stations/nope/tracks?filename=a.wav", data=raw)
        self.assertEqual(status, 404)

    def test_04_patch_track(self):
        tid = self.track_ids[0]
        status, data, _ = self.req("PATCH", f"/api/stations/{self.slug}/tracks/{tid}",
                                   json_body={"title": "Ночная дорога", "artist": "Konchelga"})
        self.assertEqual(status, 200, data)
        self.assertEqual(data["track"]["title"], "Ночная дорога")
        self.assertEqual(data["track"]["artist"], "Konchelga")

    def test_05_icon(self):
        raw = (self.src / "cover.png").read_bytes()
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/icon?filename=cover.png", data=raw)
        self.assertEqual(status, 200, data)
        st = data["station"]
        self.assertIsNotNone(st["icon_url"])
        status, png, hdrs = self.req("GET", f"/api/stations/{self.slug}/icon")
        self.assertEqual(status, 200)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        try:
            from PIL import Image
            import io
            with Image.open(io.BytesIO(png)) as im:
                self.assertEqual(im.size, (512, 512))
                self.assertEqual(im.mode, "RGBA")
        except ImportError:
            pass
        # bad image extension rejected
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/icon?filename=bad.txt", data=b"x")
        self.assertEqual(status, 400)

    def test_06_reorder(self):
        a, b = self.track_ids
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/order", json_body={"ids": [b, a]})
        self.assertEqual(status, 200, data)
        self.assertEqual([t["id"] for t in data["station"]["tracks"]], [b, a])
        status, _, _ = self.req("POST", f"/api/stations/{self.slug}/order", json_body={"ids": [a]})
        self.assertEqual(status, 400)
        # put back: a, b
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/order", json_body={"ids": [a, b]})
        self.assertEqual(status, 200)

    def test_07_patch_station(self):
        status, data, _ = self.req("PATCH", f"/api/stations/{self.slug}",
                                   json_body={"name": "Konchelga FM", "tagline": "Ночные дороги", "genre": "Synthwave", "color": "#2ee6d6"})
        self.assertEqual(status, 200, data)
        st = data["station"]
        self.assertEqual(st["name"], "Konchelga FM")
        self.assertEqual(st["color"], "#2ee6d6")
        status, _, _ = self.req("PATCH", f"/api/stations/{self.slug}", json_body={"color": "red"})
        self.assertEqual(status, 400)

    def test_08_build(self):
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/build", json_body={"format": "ogg"})
        self.assertEqual(status, 200, data)
        b = data["build"]
        self.assertTrue(b["ok"])
        self.assertEqual(b["tracks"], 2)
        out = Path(b["dir"])
        self.assertTrue((out / "konchelga-radio.json").is_file())
        self.assertTrue((out / "playlist.m3u8").is_file())
        self.assertTrue((out / "icon.png").is_file())
        self.assertTrue((out / "README.txt").is_file())
        self.assertTrue((out / "audio").is_dir())
        oggs = sorted((out / "audio").glob("*.ogg"))
        self.assertEqual(len(oggs), 2)
        self.assertTrue(oggs[0].name.startswith("01 - Konchelga - Ночная дорога"))
        manifest = json.loads((out / "konchelga-radio.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["format"], "konchelga-radio/1")
        self.assertEqual(manifest["station"]["name"], "Konchelga FM")
        self.assertEqual([t["title"] for t in manifest["tracks"]], ["Ночная дорога", "Second Track"])
        bbc = out / "bbc-custom-radio" / "Konchelga FM"
        self.assertTrue(bbc.is_dir())
        self.assertTrue((bbc / "icon.png").is_file())
        self.assertEqual(len(list(bbc.glob("*.ogg"))), 2)
        self.assertFalse(any(p.is_dir() for p in bbc.iterdir()))
        zpath = Path(b["zip"])
        self.assertTrue(zpath.is_file())
        with zipfile.ZipFile(zpath) as zf:
            names = zf.namelist()
            self.assertIn("konchelga-radio.json", names)
            self.assertIn("bbc-custom-radio/Konchelga FM/icon.png", names)

    def test_09_audio_stream_with_range(self):
        tid = self.track_ids[0]
        url = f"{self.base}/api/stations/{self.slug}/tracks/{tid}/audio"
        r = urllib.request.Request(url, headers={"Range": "bytes=0-99"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            self.assertEqual(resp.status, 206)
            self.assertEqual(len(resp.read()), 100)
            self.assertEqual(resp.headers.get("Accept-Ranges"), "bytes")
            self.assertTrue(resp.headers.get("Content-Range", "").startswith("bytes 0-99/"))

    def test_10_install(self):
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/install", json_body={})
        self.assertEqual(status, 200, data)
        inst = data["install"]
        self.assertEqual(inst["installed"], ["Konchelga FM"])
        self.assertFalse(inst["runtime_present"])
        self.assertTrue(inst["note"])
        dest = TMP / "VODKA" / "custom-radios" / "Konchelga FM"
        self.assertTrue(dest.is_dir())
        self.assertTrue((dest / "icon.png").is_file())
        self.assertEqual(len(list(dest.glob("*.ogg"))), 2)
        status, state, _ = self.req("GET", "/api/state")
        self.assertIn("Konchelga FM", state["runtime"]["installed"])
        # uninstall
        status, data, _ = self.req("POST", f"/api/stations/{self.slug}/uninstall", json_body={})
        self.assertEqual(status, 200, data)
        self.assertFalse(dest.exists())

    def test_11_download(self):
        status, raw, hdrs = self.req("GET", f"/api/stations/{self.slug}/download")
        self.assertEqual(status, 200)
        self.assertEqual(raw[:2], b"PK")

    def test_12_static_ui(self):
        status, raw, hdrs = self.req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Konchelga", raw.decode("utf-8"))
        status, raw, _ = self.req("GET", "/static/app.js")
        self.assertEqual(status, 200)
        status, raw, _ = self.req("GET", "/static/../server.py")
        self.assertIn(status, (400, 404))

    def test_13_delete_station(self):
        status, data, _ = self.req("DELETE", f"/api/stations/{self.slug}")
        self.assertEqual(status, 200, data)
        status, _, _ = self.req("GET", f"/api/stations/{self.slug}")
        self.assertEqual(status, 404)
        status, state, _ = self.req("GET", "/api/state")
        self.assertEqual(state["stations"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
