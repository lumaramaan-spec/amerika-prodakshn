"""Umumiy yordamchi funksiyalar: ffmpeg chaqirish, yo'llar, log."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

# Tayyor .exe sifatida ishlasa — papkalar exe yonida; aks holda repozitoriy ildizi
ROOT = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent)

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".mts", ".m2ts", ".webm", ".3gp"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


def log(msg: str) -> None:
    print(f"[amerika] {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"[amerika] DIQQAT: {msg}", flush=True)


def workspace() -> Path:
    """Ish papkasi. AMERIKA_HOME o'zgaruvchisi bilan almashtirish mumkin."""
    env = os.environ.get("AMERIKA_HOME")
    return Path(env).resolve() if env else ROOT / "ish"


def ws_dirs() -> dict[str, Path]:
    w = workspace()
    d = {
        "root": w,
        "yuklash": w / "01_YUKLASH",
        "variantlar": w / "02_VARIANTLAR",
        "tasdiq": w / "03_TASDIQLANGAN",
        "musiqa": w / "MUSIQA",
        "sfx": w / "SFX",
        "luts": w / "LUTS",
    }
    return d


def ensure_workspace() -> dict[str, Path]:
    d = ws_dirs()
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    for mood in ("energetic", "cinematic", "country", "calm"):
        (d["musiqa"] / mood).mkdir(exist_ok=True)
    return d


@lru_cache(maxsize=1)
def ffmpeg_bin() -> str:
    local = ROOT / "ffmpeg" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    exe = str(local) if local.exists() else shutil.which("ffmpeg")
    if not exe:
        sys.exit("FFmpeg topilmadi. Windows'da:  winget install Gyan.FFmpeg  (keyin terminalni qayta oching)")
    return exe


@lru_cache(maxsize=1)
def ffprobe_bin() -> str:
    local = ROOT / "ffmpeg" / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    exe = str(local) if local.exists() else shutil.which("ffprobe")
    if not exe:
        sys.exit("ffprobe topilmadi. FFmpeg to'liq o'rnatilganini tekshiring.")
    return exe


def run(cmd: list[str], cwd: Path | None = None, quiet: bool = True) -> subprocess.CompletedProcess:
    """ffmpeg/ffprobe ni ishga tushiradi; xato bo'lsa oxirgi qatorlarni ko'rsatadi."""
    res = subprocess.run(
        cmd, cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if res.returncode != 0:
        tail = res.stderr.decode("utf-8", "replace").strip().splitlines()[-25:]
        raise RuntimeError("Buyruq xato bilan tugadi:\n  " + " ".join(cmd[:12]) + " ...\n" + "\n".join(tail))
    if not quiet:
        sys.stderr.write(res.stderr.decode("utf-8", "replace"))
    return res


def ffmpeg(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return run([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", *args], cwd=cwd)


def read_json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(p: Path, data) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def list_media(folder: Path, exts: set[str]) -> list[Path]:
    return sorted(p for p in Path(folder).rglob("*") if p.is_file() and p.suffix.lower() in exts
                  and not p.name.startswith("."))


def fmt_time(t: float) -> str:
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m):02d}:{s:05.2f}"
