#!/usr/bin/env python3
"""Session 117 / run 61: prepare the three MOBLAND station tracks (v0.47.0).

Sources (downloaded via yt-dlp from YouTube, AAC audio; YouTube IDs recorded below):
  - Starburster - Fontaines D.C. (MobLand opening theme): yt KHocVRUlvkk, trackid 1008
  - The Foggy Dew - The Young Dubliners:                    yt QtQE0Q6Vj8o, trackid 1010
  - Lust For Life (The Prodigy Remix) - Iggy Pop:           yt VyQgNdxtGiQ, trackid 1012

For each source audio (either the original .mp4 in --src-dir or the preserved
`_src.m4a` in --assets) the script:
  1. decodes audio to 48 kHz stereo float WAV (ffmpeg, no gain);
  2. measures EBU R128 integrated loudness / true peak;
  3. applies gain + look-ahead limiter (-10.3 LUFS target, -1.0 dBTP TP ceiling);
  4. encodes Ogg Opus CBR 256 kbps, 20 ms frames (-application audio);
  5. builds the AWC bank with make_awc.py (21 stock-shaped markers incl. MK_TRACKID);
  6. saves a stream-copied audio-only `_src.m4a` next to .opus/.awc;
  7. enforces the packet gate (all packets 640 B, 0 over gate), MK_TRACKID and beat grid,
     loudness and true-peak gates.

Usage:
  python mods/konchelga_radio/tools/prep_mobland_audio.py
  python mods/konchelga_radio/tools/prep_mobland_audio.py --src-dir work/session117/src
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TOOLS = HERE
sys.path.insert(0, str(TOOLS))

import build_v0410 as b41  # noqa: E402
import loudness_measure as lm  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

FFMPEG = Path(r"C:\ffmpeg\bin\ffmpeg.exe")
FFPROBE = Path(r"C:\ffmpeg\bin\ffprobe.exe")
TARGET_I = -10.3
TP_CEIL = -1.0

TRACKS = [
    dict(key="starburster", src="KHocVRUlvkk.mp4", yt="KHocVRUlvkk", stream="mobland_starburster",
         title_id=1008, asset="mobland_starburster"),
    dict(key="foggy_dew", src="foggy_dew.mp4", yt="QtQE0Q6Vj8o", stream="mobland_foggy_dew",
         title_id=1010, asset="mobland_foggy_dew"),
    dict(key="lust_for_life", src="lust_for_life.mp4", yt="VyQgNdxtGiQ", stream="mobland_lust_for_life",
         title_id=1012, asset="mobland_lust_for_life"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"cmd failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stderr[-1200:]}")
    return r


def probe(path: Path) -> dict:
    r = run([str(FFPROBE), "-v", "error", "-show_entries",
             "format=duration,size,bit_rate:stream=index,codec_type,codec_name,sample_rate,channels,bit_rate",
             "-of", "json", str(path)])
    return json.loads(r.stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-dir", type=Path, default=REPO / "work/session117/src",
                    help="folder with original downloaded .mp4 files (optional if _src.m4a exist)")
    ap.add_argument("--assets", type=Path, default=REPO / "mods/konchelga_radio/assets/audio")
    ap.add_argument("--work-dir", type=Path, default=REPO / "work/session117/prep_mobland_work")
    ap.add_argument("--report", type=Path, default=REPO / "mods/konchelga_radio/evidence/run61/audio_prep.json")
    args = ap.parse_args()

    build = args.work_dir / "audio"
    build.mkdir(parents=True, exist_ok=True)
    args.assets.mkdir(parents=True, exist_ok=True)
    report = dict(target_lufs=TARGET_I, tp_ceiling_dbtp=TP_CEIL, tracks=[])
    for t in TRACKS:
        src_mp4 = args.src_dir / t["src"]
        m4a = args.assets / f"{t['asset']}_src.m4a"
        src = src_mp4 if src_mp4.is_file() else m4a
        if not src.is_file():
            raise SystemExit(f"missing source {src_mp4} and fallback {m4a}")
        pinfo = probe(src)
        astream = [s for s in pinfo["streams"] if s["codec_type"] == "audio"][0]
        dur_src = float(pinfo["format"]["duration"])
        wav = build / f"{t['asset']}.wav"
        run([str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn",
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", str(wav)])
        m0 = lm.measure_ebu_r128(wav, FFMPEG)
        plan = lm.plan_gain(m0["I"], m0["TP"], TARGET_I, TP_CEIL)
        gain = plan["gain_db"]
        opus = args.assets / f"{t['asset']}.opus"
        limiter = "alimiter=limit=0.82:attack=10:release=100:level=disabled"
        hist = []
        for it in range(10):
            af = f"volume={gain:.2f}dB,{limiter}"
            run([str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav),
                 "-af", af, "-ar", "48000", "-ac", "2",
                 "-c:a", "libopus", "-b:a", "256k", "-vbr", "off", "-frame_duration", "20",
                 "-application", "audio", "-compression_level", "10", str(opus)])
            m1 = lm.measure_ebu_r128(opus, FFMPEG)
            hist.append(dict(iter=it, gain_db=round(gain, 2), I=m1["I"], TP=m1["TP"], LRA=m1["LRA"]))
            if abs(m1["I"] - TARGET_I) <= 0.1 and m1["TP"] <= TP_CEIL:
                break
            if m1["TP"] > TP_CEIL and abs(m1["I"] - TARGET_I) <= 0.1:
                break
            gain += (TARGET_I - m1["I"])
        gain_applied = round(gain, 2)

        awc = args.assets / f"{t['asset']}.awc"
        raw_opus = opus.read_bytes()
        _, pre_skip, _packets, granule = ma.parse_ogg(raw_opus)
        samples = granule - pre_skip
        marks = ma.default_markers(samples, t["title_id"])
        raw_awc, _info = ma.build_awc(opus, t["stream"], markers=marks, title_id=t["title_id"])
        awc.write_bytes(raw_awc)
        back = ma.parse_back(raw_awc)
        pk = b41.scan_packets(raw_awc)
        streams = na.parse_awc(raw_awc, awc.name)

        if src.resolve() != m4a.resolve():
            run([str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn",
                 "-c:a", "copy", str(m4a)])
        mk = [m for m in back["markers"] if m[0] == ma.MK_TRACKID]
        tid = struct.unpack("<f", struct.pack("<I", mk[0][1]))[0]
        beat = [(m[2] // 48, int(round(struct.unpack("<f", struct.pack("<I", m[1]))[0])))
                for m in back["markers"] if m[0] == ma.MK_BEAT]
        dur_ms_awc = streams[0].duration_ms
        cue = list(ma.cue_grid((back["ns"] // 2) * 1000.0 / 48000.0))
        rec = dict(
            key=t["key"], youtube_id=t["yt"], source_used=str(src),
            source_audio=dict(codec=astream["codec_name"], sample_rate=int(astream["sample_rate"]),
                              channels=astream["channels"], bitrate=int(astream["bit_rate"]),
                              duration_s=round(dur_src, 3)),
            wav_measure=dict(I=m0["I"], LRA=m0["LRA"], TP=m0["TP"]),
            gain_db=gain_applied, plan=plan, limiter=limiter, iterations=hist,
            opus=dict(bytes=len(raw_opus), sha256=hashlib.sha256(raw_opus).hexdigest(),
                      measured=dict(I=m1["I"], LRA=m1["LRA"], TP=m1["TP"])),
            awc=dict(path=str(awc.relative_to(REPO)), bytes=len(raw_awc),
                     sha256=hashlib.sha256(raw_awc).hexdigest(),
                     cid=f"0x{back['cid']:08x}", ns=back["ns"], samples=samples, duration_ms=dur_ms_awc,
                     blocks=back["blocks"], channels=back["channels"], markers=len(back["markers"]),
                     trackid=tid, mark_trackid=t["title_id"], beat_markers=beat, cue_grid_match=(beat == cue),
                     packets=pk),
            m4a_src=dict(path=str(m4a.relative_to(REPO)), bytes=m4a.stat().st_size,
                         sha256=hashlib.sha256(m4a.read_bytes()).hexdigest()),
            stream=t["stream"], stream_id=f"0x{ma.stream_id(t['stream']):08x}", title_id=t["title_id"],
        )
        print(json.dumps({k: rec[k] for k in ("key", "gain_db", "awc")}, ensure_ascii=False))
        if pk["packets"] != (back["ns"] // 2 + 959) // 960:
            print(f"  WARN packets {pk['packets']} vs expected {(back['ns'] // 2 + 959) // 960}")
        if pk["over_gate"] or pk["max"] > 640 or pk["min"] != 640:
            raise SystemExit(f"packet gate failed for {t['asset']}: {pk}")
        if tid != float(t["title_id"]) or beat != cue:
            raise SystemExit(f"markers/trackid mismatch for {t['asset']}")
        if abs(m1["I"] - TARGET_I) > 0.3:
            raise SystemExit(f"loudness off target for {t['asset']}: {m1['I']} LUFS")
        if m1["TP"] > TP_CEIL + 1e-9:
            raise SystemExit(f"true peak above ceiling for {t['asset']}: {m1['TP']} dBTP")
        report["tracks"].append(rec)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("WROTE", args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
