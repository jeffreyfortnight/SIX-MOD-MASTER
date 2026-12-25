#!/usr/bin/env python3
"""EBU R128 loudness measurement (integrated LUFS / true peak dBTP / LRA) via ffmpeg.

Used by the v0.43.0+ build gate so owner music loudness is matched to measured stock radio
music instead of assumed levels.  Standard library only (subprocess to ffmpeg + vicerpf).
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FFMPEG = Path(r"C:\ffmpeg\bin\ffmpeg.exe")

# Field patterns use plain character classes (no backslash escapes) for shell safety.
_NUM = "(-?(?:[0-9]+[.]?[0-9]*|inf))"
RE_I = re.compile("\n[ ]*I:[ ]+" + _NUM + "[ ]+LUFS")
RE_LRA = re.compile("\n[ ]*LRA:[ ]+" + _NUM + "[ ]+LU")
RE_TP = re.compile("\n[ ]*Peak:[ ]+" + _NUM + "[ ]+dBFS")


def _to_float(text: str) -> float:
    return float("-inf") if "inf" in text else float(text)


def measure_ebu_r128(path: Path, ffmpeg: Path = FFMPEG) -> dict:
    """Measure integrated loudness I (LUFS), loudness range LRA (LU) and true peak (dBTP)."""
    r = subprocess.run(
        [str(ffmpeg), "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        stdin=subprocess.DEVNULL, timeout=900,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({r.returncode}) on {path}: {r.stderr[-400:]}")
    idx = r.stderr.rfind("Summary:")
    if idx < 0:
        raise RuntimeError(f"no ebur128 Summary block for {path}")
    summary = r.stderr[idx:]
    out = {}
    for key, rx in (("I", RE_I), ("LRA", RE_LRA), ("TP", RE_TP)):
        m = rx.search(summary)
        if not m:
            raise RuntimeError(f"cannot parse {key} in ebur128 summary for {path}: {summary}")
        out[key] = _to_float(m.group(1))
    return out


def convert_awc_to_wav(vicerpf: Path, awc: Path, out_dir: Path, exe: Path | None = None) -> Path:
    """Convert one AWC (entry inside an RPF path or loose file) to 16-bit 48 kHz WAV via vicerpf."""
    cmd = [str(vicerpf), "convert", awc.as_posix(), "--wav", "-o", str(out_dir)]
    if exe is not None:
        cmd += ["--exe", str(exe)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"vicerpf convert failed ({r.returncode}) for {awc}: {r.stderr[-400:]}\n{r.stdout[-400:]}")
    # convert preserves the entry path inside the RPF tree (e.g. audio.rpf/sfx/.../x.awc.wav)
    rel_tail = Path(*Path(awc.as_posix()).parts[-4:]) if awc.as_posix().count("/") >= 4 else Path(awc.name)
    expected = out_dir / rel_tail.parent / (awc.name + ".wav")
    hits = [expected] if expected.is_file() else sorted(
        out_dir.rglob(awc.name + ".wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not hits:
        raise RuntimeError(f"vicerpf produced no WAV for {awc} in {out_dir}: {r.stdout[-300:]}")
    return hits[0]


def stock_reference(stock_entries: list[tuple[str, str]], vicerpf: Path, exe: Path,
                    work_dir: Path, ffmpeg: Path = FFMPEG, workers: int = 6) -> dict:
    """Measure stock music tracks given as (name, entry_path_in_rpf).

    Returns per-track rows plus stock_I_median / stock_TP_median / stock_TP_max.
    """
    work_dir.mkdir(parents=True, exist_ok=True)

    def one(item: tuple[str, str]) -> dict:
        name, entry = item
        wav = convert_awc_to_wav(vicerpf, Path(entry), work_dir / name, exe)
        m = measure_ebu_r128(wav, ffmpeg)
        return {"name": name, "entry": entry, "wav": str(wav), **m}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, stock_entries))
    is_sorted = sorted(r["I"] for r in rows)
    tps_sorted = sorted(r["TP"] for r in rows)
    return {
        "tracks": len(rows),
        "rows": rows,
        "stock_I_median": round(statistics.median(is_sorted), 3),
        "stock_I_mean": round(statistics.mean(is_sorted), 3),
        "stock_I_min": min(is_sorted),
        "stock_I_max": max(is_sorted),
        "stock_TP_median": round(statistics.median(tps_sorted), 3),
        "stock_TP_max": max(tps_sorted),
    }


def plan_gain(our_i: float, our_tp: float, target_i: float, tp_ceiling: float) -> dict:
    """Compute gain (dB) that brings our integrated LUFS to target_i without exceeding tp_ceiling.

    gain = min(target_i - our_i, tp_ceiling - our_tp).  Cut-only when our loudness is already
    above target, and when the integrated-loudness match would push true peak over the ceiling
    the gain is TP-limited (reported explicitly, never hidden).
    """
    want_db = target_i - our_i
    headroom_db = tp_ceiling - our_tp
    gain_db = min(want_db, headroom_db)
    limited = gain_db < want_db - 1e-9
    return {
        "gain_db": round(gain_db, 2),
        "want_gain_db": round(want_db, 2),
        "tp_headroom_db": round(headroom_db, 2),
        "tp_limited": limited,
        "predicted_I": round(our_i + gain_db, 2),
        "predicted_TP": round(our_tp + gain_db, 2),
    }


def measure_awc_file(awc: Path, work_dir: Path, vicerpf: Path, exe: Path,
                     game_dir: Path | None = None, ffmpeg: Path = FFMPEG) -> dict:
    """End-to-end EBU R128 loudness of one loose .awc file decoded by vicerpf.

    vicerpf `convert` reads entries inside RPF9 archives, so the loose AWC is wrapped into a
    tiny throwaway RPF in `work_dir` built from a copy of stock `appdata0.rpf` (8.6 KB).
    Nothing in the game folder is ever written.  Returns {I, LRA, TP, wav, wrapper_entry,
    wrapper_bytes_verified}.
    """
    import hashlib
    import shutil

    work_dir.mkdir(parents=True, exist_ok=True)
    if game_dir is None:
        game_dir = exe.parent
    tpl_src = game_dir / "appdata0.rpf"
    if not tpl_src.is_file():
        raise RuntimeError(f"stock template appdata0.rpf missing at {tpl_src}")
    stamp = hashlib.sha256(awc.read_bytes()).hexdigest()[:12]
    sub = work_dir / f"{awc.stem}_{stamp}"
    sub.mkdir(parents=True, exist_ok=True)
    tpl = sub / "tpl.rpf"
    shutil.copy2(tpl_src, tpl)
    wrapped = sub / "wrapped.rpf"

    def run_v(args: list[str], binary: bool = False) -> subprocess.CompletedProcess:
        kw = {} if binary else {"text": True, "encoding": "utf-8", "errors": "replace"}
        r = subprocess.run([str(vicerpf), *args, "--exe", str(exe)], capture_output=True, **kw)
        if r.returncode != 0:
            tail = r.stderr[-300:] if binary else r.stderr[-300:]
            out_tail = r.stdout[-300:] if not binary else r.stdout[-100:]
            raise RuntimeError(f"vicerpf {' '.join(args)} failed ({r.returncode}): {tail} {out_tail}")
        return r

    def ls_entries(rpf: Path) -> set[str]:
        r = run_v(["ls", str(rpf)])
        return {ln.strip().split("/")[-1] for ln in r.stdout.splitlines() if ln.strip()}

    base_names = ls_entries(tpl)
    run_v(["add", str(tpl), f"{awc.stem}.awc", str(awc), "-o", str(wrapped)])
    after = sorted(ls_entries(wrapped))
    new_names = [n for n in after if n not in base_names]
    # fall back to scanning all entries if name collided with a template entry
    candidates = [str(wrapped / n) for n in new_names] or [str(wrapped / n) for n in after]
    want_sha = hashlib.sha256(awc.read_bytes()).hexdigest()
    for cand in candidates:
        try:
            r = run_v(["cat", cand], binary=True)
            if hashlib.sha256(r.stdout).hexdigest() == want_sha:
                wav_dir = sub / "wav"
                run_v(["convert", cand, "--wav", "-o", str(wav_dir)])
                wavs = list(wav_dir.rglob("*.wav"))
                if not wavs:
                    continue
                m = measure_ebu_r128(wavs[0], ffmpeg)
                return {"I": m["I"], "LRA": m["LRA"], "TP": m["TP"],
                        "wav": str(wavs[0]), "wrapper_entry": cand,
                        "wrapper_bytes_verified": True,
                        "awc_bytes": awc.stat().st_size,
                        "awc_sha256": hashlib.sha256(awc.read_bytes()).hexdigest()}
        except RuntimeError:
            continue
    raise RuntimeError(f"could not read back AWC bytes from wrapper for {awc}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--measure", type=Path, help="measure one audio file (WAV/Ogg/AWC-converted)")
    ap.add_argument("--ffmpeg", type=Path, default=FFMPEG)
    a = ap.parse_args()
    if a.measure:
        print(json.dumps(measure_ebu_r128(a.measure, a.ffmpeg), indent=2))
        return 0
    ap.error("pass --measure PATH")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
