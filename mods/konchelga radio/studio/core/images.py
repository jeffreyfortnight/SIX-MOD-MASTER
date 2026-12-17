"""Station image processing: any picture -> square RGBA PNG icon."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import audio as _audio

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class ImageError(RuntimeError):
    pass


def make_icon(src: str | Path, dst: str | Path, size: int = 512) -> Path:
    """Fit the picture into a square canvas without cropping; save as PNG (RGBA)."""
    src = Path(src)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import Image, ImageOps  # type: ignore
    except Exception:  # Pillow is optional; ffmpeg is the fallback
        Image = None  # type: ignore

    if Image is not None:
        try:
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                if getattr(im, "is_animated", False):
                    im.seek(0)
                im = im.convert("RGBA")
                im.thumbnail((size, size), Image.LANCZOS)
                canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
                tmp = dst.with_suffix(".tmp.png")
                canvas.save(tmp, "PNG", optimize=True)
                tmp.replace(dst)
                return dst
        except Exception:
            # corrupted / unsupported by Pillow -> let ffmpeg try
            pass

    ff = _audio.ffmpeg()
    tmp = dst.with_suffix(".tmp.png")
    vf = (
        f"scale={size}:{size}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"format=rgba,pad={size}:{size}:(ow-iw)/2:(oh-ih)/2:color=black@0"
    )
    cmd = [
        ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
        "-vf", vf, "-frames:v", "1", str(tmp),
    ]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=_CREATE_NO_WINDOW)
    if p.returncode != 0 or not tmp.exists():
        raise ImageError("Не удалось обработать изображение (поддерживаются PNG, JPG, WEBP, BMP, GIF)")
    tmp.replace(dst)
    return dst
