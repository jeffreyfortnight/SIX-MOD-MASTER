"""Install built Konchelga Radio station packs into the game layer.

Today the working runtime backend is the third-party Custom Radio module (bbc-mods):
it turns every folder inside ``<VODKA>/custom-radios/`` that contains audio files into a
radio station (folder name = station name, ``icon.png`` inside = wheel icon).

Usage (CLI):
    python install.py --status
    python install.py --dist "..\\dist\\my-station"
    python install.py --dist "..\\dist\\my-station" --dry-run
    python install.py --uninstall "My Station"
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".wma"}

DEFAULT_VODKA_DIR = r"C:\unreal_project\VODKA"

RUNTIME_NOTE = (
    "Файлы станции установлены в custom-radios. Чтобы станции зазвучали и появились в радиоколесе, "
    "в VODKA должен быть установлен рантайм Custom Radio (сторонний мод bbc-mods): без него VODKA "
    "эту папку не читает. Собственный рантайм Konchelga Radio пока в разработке."
)


class InstallError(RuntimeError):
    pass


def find_vodka_dir() -> Path | None:
    candidates: list[Path] = []
    env = os.environ.get("KONCHELGA_VODKA_DIR")
    if env:
        candidates.append(Path(env))
    candidates.append(Path(DEFAULT_VODKA_DIR))
    for c in candidates:
        try:
            if c.is_dir() and ((c / "vodka.exe").exists() or (c / "vodka-launcher.exe").exists()):
                return c
        except OSError:
            continue
    return None


def custom_radios_dir(vodka_dir: str | Path) -> Path:
    return Path(vodka_dir) / "custom-radios"


def runtime_status(vodka_dir: str | Path | None = None) -> dict:
    vd = Path(vodka_dir) if vodka_dir else find_vodka_dir()
    status: dict = {
        "vodka_dir": str(vd) if vd else None,
        "vodka_found": bool(vd and vd.is_dir()),
        "custom_radios_dir": None,
        "custom_radios_exists": False,
        "installed": [],
        "runtime_present": False,
        "runtime_note": RUNTIME_NOTE,
    }
    if not status["vodka_found"]:
        return status
    cr = custom_radios_dir(vd)
    status["custom_radios_dir"] = str(cr)
    status["custom_radios_exists"] = cr.is_dir()
    if cr.is_dir():
        names = []
        for d in sorted(cr.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.name.startswith("."):
                continue
            has_audio = any(f.is_file() and f.suffix.lower() in AUDIO_EXTS for f in d.iterdir())
            if has_audio:
                names.append(d.name)
        status["installed"] = names
    markers = [vd / "xinput1_4.dll", vd / "bbc_mods.dll", vd / "mods" / "custom_radio.dll"]
    status["runtime_present"] = any(m.exists() for m in markers)
    return status


def install_pack(dist_dir: str | Path, vodka_dir: str | Path | None = None, dry_run: bool = False) -> dict:
    dist = Path(dist_dir)
    bbc_root = dist / "bbc-custom-radio"
    if not bbc_root.is_dir():
        raise InstallError(f"В пакете нет папки bbc-custom-radio: {dist}")

    vd = Path(vodka_dir) if vodka_dir else find_vodka_dir()
    if vd is None or not vd.is_dir():
        raise InstallError(
            "Папка VODKA не найдена. Укажите её вручную (KONCHELGA_VODKA_DIR или --vodka)."
        )
    cr = custom_radios_dir(vd)
    if not dry_run:
        cr.mkdir(parents=True, exist_ok=True)

    installed: list[str] = []
    for folder in sorted(p for p in bbc_root.iterdir() if p.is_dir()):
        if folder.name.startswith("."):
            continue
        dest = cr / folder.name
        if dest.parent != cr:
            raise InstallError(f"Некорректное имя станции: {folder.name}")
        installed.append(folder.name)
        if dry_run:
            continue
        tmp = cr / (".installing-" + folder.name)
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(folder, tmp)
        if dest.exists():
            shutil.rmtree(dest)
        tmp.rename(dest)

    status = runtime_status(vd)
    return {
        "ok": True,
        "dry_run": dry_run,
        "installed": installed,
        "dest_dir": str(cr),
        "vodka_dir": str(vd),
        "runtime_present": status["runtime_present"],
        "note": "" if status["runtime_present"] else RUNTIME_NOTE,
    }


def uninstall_station(name: str, vodka_dir: str | Path | None = None) -> dict:
    vd = Path(vodka_dir) if vodka_dir else find_vodka_dir()
    if vd is None:
        raise InstallError("Папка VODKA не найдена")
    cr = custom_radios_dir(vd)
    dest = cr / name
    if dest.parent != cr or not name or name.startswith("."):
        raise InstallError(f"Некорректное имя станции: {name}")
    removed = False
    if dest.is_dir():
        shutil.rmtree(dest)
        removed = True
    return {"ok": True, "removed": removed, "station": name, "dest_dir": str(cr)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Konchelga Radio — установка станций в игру")
    ap.add_argument("--status", action="store_true", help="показать статус VODKA / custom-radios")
    ap.add_argument("--dist", help="папка собранного пакета (dist\\<slug>)")
    ap.add_argument("--vodka", help="папка VODKA (по умолчанию C:\\unreal_project\\VODKA)")
    ap.add_argument("--dry-run", action="store_true", help="только показать, что будет сделано")
    ap.add_argument("--uninstall", metavar="STATION", help="удалить станцию из custom-radios")
    args = ap.parse_args(argv)

    try:
        if args.status:
            print(json.dumps(runtime_status(args.vodka), ensure_ascii=False, indent=2))
        elif args.uninstall:
            print(json.dumps(uninstall_station(args.uninstall, args.vodka), ensure_ascii=False, indent=2))
        elif args.dist:
            print(json.dumps(install_pack(args.dist, args.vodka, args.dry_run), ensure_ascii=False, indent=2))
        else:
            ap.print_help()
            return 2
    except InstallError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    raise SystemExit(main())
