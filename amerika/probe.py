"""ffprobe orqali video ma'lumotlari (o'lcham, fps, HDR, aylantirish, ovoz)."""
from __future__ import annotations

import json
from pathlib import Path

from .util import ffprobe_bin, run


def _fps(rate: str) -> float:
    try:
        n, d = rate.split("/")
        return float(n) / float(d) if float(d) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe(path: Path) -> dict:
    res = run([ffprobe_bin(), "-v", "error", "-print_format", "json",
               "-show_streams", "-show_format", str(path)])
    data = json.loads(res.stdout)
    v = next((s for s in data["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in data["streams"] if s.get("codec_type") == "audio"), None)
    if v is None:
        raise ValueError(f"Video oqimi topilmadi: {path}")

    rotation = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rotation = int(round(float(sd["rotation"])))
    rotation = int(v.get("tags", {}).get("rotate", rotation)) % 360

    w, h = int(v["width"]), int(v["height"])
    if rotation in (90, 270):
        w, h = h, w

    duration = float(data["format"].get("duration") or v.get("duration") or 0)
    fps = _fps(v.get("avg_frame_rate", "0/1")) or _fps(v.get("r_frame_rate", "0/1")) or 30.0
    transfer = v.get("color_transfer", "") or ""
    return {
        "path": str(path),
        "duration": duration,
        "width": w,
        "height": h,
        "fps": round(fps, 3),
        "codec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "hdr": transfer in ("smpte2084", "arib-std-b67"),
        "transfer": transfer,
        "has_audio": a is not None,
    }
