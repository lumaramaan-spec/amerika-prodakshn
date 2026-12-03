"""Buyruqlar:

  python -m amerika sozla                      # birinchi sozlash: papkalar, LUT, SFX, tekshiruv
  python -m amerika avto [LOYIHA ...]          # to'liq avtomatik montaj, bir nechta variant
  python -m amerika tahlil LOYIHA              # faqat tahlil (Claude kadrlarni ko'rishi uchun)
  python -m amerika render EDL.json            # Claude tahrirlagan EDL ni render qilish
  python -m amerika tasdiq LOYIHA N            # N-variantni tasdiqlash
  python -m amerika uslublar                   # uslublar ro'yxati
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import webbrowser
import zlib
from pathlib import Path

from . import analyze, captions, edl as edlmod, music, render, review
from .luts import ensure_luts
from .sfx import ensure_sfx
from .styles import FORMATS, STYLES, resolve_styles
from .util import (VIDEO_EXT, ensure_workspace, ffmpeg_bin, fmt_time, list_media, log, read_json,
                   warn, write_json)


# ---------------------------------------------------------------- imkoniyatlar
def capabilities(refresh: bool = False) -> dict:
    d = ensure_workspace()
    cache = d["root"] / ".imkoniyatlar.json"
    exe = ffmpeg_bin()
    key = f"{exe}:{os.path.getmtime(exe)}"
    old = read_json(cache)
    if old and old.get("key") == key and not refresh:
        return old
    filters = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    has = lambda name: any(line.split()[1:2] == [name] for line in filters.splitlines() if line.strip())
    caps = {"key": key, "zscale": has("zscale"), "ass": has("ass"), "lut3d": has("lut3d"),
            "sidechaincompress": has("sidechaincompress"), "nvenc": False}
    test = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                           "color=s=256x256:d=0.2", "-c:v", "h264_nvenc", "-f", "null", "-"],
                          capture_output=True)
    caps["nvenc"] = test.returncode == 0
    write_json(cache, caps)
    return caps


def cmd_sozla(a) -> None:
    d = ensure_workspace()
    log(f"Ish papkasi: {d['root']}")
    ensure_luts(d["luts"], force=True)
    ensure_sfx(d["sfx"])
    caps = capabilities(refresh=True)
    ok = lambda b: "HA" if b else "YO'Q"
    print(f"""
  FFmpeg:            {ffmpeg_bin()}
  LUT (rang):        {ok(caps['lut3d'])}
  HDR -> SDR:        {ok(caps['zscale'])}   (S24 Ultra HDR10+ videolar uchun)
  Subtitr/sarlavha:  {ok(caps['ass'])}
  NVIDIA tezlatgich: {ok(caps['nvenc'])}
""")
    try:
        import faster_whisper  # noqa: F401
        print("  Subtitr (faster-whisper): HA")
    except ImportError:
        print("  Subtitr (faster-whisper): YO'Q  ->  pip install faster-whisper")
    tracks = music.library(d["musiqa"])
    print(f"  Musiqa treklari:   {len(tracks)} ta  ({d['musiqa']})")
    if not tracks:
        warn("MUSIQA papkasi bo'sh. energetic / cinematic / country / calm papkalariga "
             "royalty-free musiqa qo'ying (README'da manbalar bor).")
    for p in ("yuklash", "variantlar", "tasdiq"):
        print(f"  {p:12s} -> {d[p]}")
    if not caps["lut3d"]:
        sys.exit("FFmpeg juda eski. Yangilang:  winget upgrade Gyan.FFmpeg")


# ---------------------------------------------------------------- loyihalar
def _gather_loose(d: dict) -> None:
    loose = [p for p in d["yuklash"].iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT]
    if loose:
        name = "loyiha_" + dt.datetime.now().strftime("%Y%m%d_%H%M")
        dest = d["yuklash"] / name
        dest.mkdir(exist_ok=True)
        for p in loose:
            shutil.move(str(p), dest / p.name)
        log(f"Yuklangan fayllar '{name}' loyihasiga yig'ildi.")


def _projects(d: dict, names: list[str]) -> list[Path]:
    if names:
        out = []
        for n in names:
            p = Path(n)
            if not p.exists():
                p = d["yuklash"] / n
            if not p.exists():
                sys.exit(f"Loyiha topilmadi: {n}")
            out.append(p.resolve())
        return out
    _gather_loose(d)
    out = []
    for p in sorted(d["yuklash"].iterdir()):
        if p.is_dir() and not (d["variantlar"] / p.name / "variantlar.json").exists():
            out.append(p)
    return out


def _clips(project: Path) -> list[Path]:
    if project.is_file():
        return [project]
    return list_media(project, VIDEO_EXT)


def _analysis(project: Path, out_dir: Path, caps: dict) -> dict[str, dict]:
    clips = _clips(project)
    if not clips:
        sys.exit(f"'{project.name}' ichida video yo'q.")
    return analyze.analyze_folder(clips, out_dir / "tahlil", caps.get("zscale", False))


def _summary(project: Path, out_dir: Path, an: dict[str, dict]) -> Path:
    """Claude uchun qisqa xulosa: har klip, eng yaxshi bo'laklar, nutq, kontakt-varaq."""
    lines = [f"# Tahlil: {project.name}", ""]
    for path, a in an.items():
        i = a["info"]
        lines.append(f"## {Path(path).name}")
        lines.append(f"- yo'l: `{path}`")
        lines.append(f"- {i['width']}x{i['height']} {i['fps']}fps, {fmt_time(i['duration'])}, "
                     f"HDR={i['hdr']}, ovoz={i['has_audio']}, nutq ulushi={a['speech_ratio']}")
        if a.get("contact_sheet"):
            lines.append(f"- kadrlar varag'i: `{a['contact_sheet']}`")
        top = sorted(a["candidates"], key=lambda c: c["score"], reverse=True)[:6]
        for c in top:
            lines.append(f"  - {c['in']:.2f}-{c['out']:.2f}s  ball={c['score']:.3f} "
                         f"tiniqlik={c['sharp']} harakat={c['motion']} silkinish={c['shake']} cx={c['cx']}")
        if a["speech"]:
            lines.append(f"- nutq bo'laklari: {a['speech'][:12]}{' ...' if len(a['speech']) > 12 else ''}")
        lines.append("")
    p = out_dir / "tahlil" / "xulosa.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def cmd_tahlil(a) -> None:
    d = ensure_workspace()
    caps = capabilities()
    for project in _projects(d, a.loyiha):
        out_dir = d["variantlar"] / project.name
        an = _analysis(project, out_dir, caps)
        if a.matn:
            for clip, x in an.items():
                if x["speech_ratio"] > 0.1:
                    captions.transcribe(Path(clip), out_dir / "tahlil", a.til)
        p = _summary(project, out_dir, an)
        log(f"Xulosa: {p}")


# ---------------------------------------------------------------- avto
def _variants_file(out_dir: Path) -> Path:
    return out_dir / "variantlar.json"


def _register(out_dir: Path, item: dict) -> None:
    vf = _variants_file(out_dir)
    items = read_json(vf, []) or []
    items = [x for x in items if x["video"] != item["video"]] + [item]
    write_json(vf, items)
    review.build_review(out_dir, items)


def _transcripts(edl: dict, out_dir: Path, lang: str) -> dict[str, list]:
    tr = {}
    if not edl.get("captions", {}).get("enabled") and edl.get("mode") != "intervyu":
        return tr
    srcs = {s.get("audio", s["video"]) for s in edl["segments"]}
    if edl.get("speech_clip"):
        srcs = {edl["speech_clip"]}
    for src in srcs:
        t = captions.transcribe(Path(src), out_dir / "tahlil", lang)
        if t:
            tr[src] = t
    return tr


def _encoder(caps: dict, want: str) -> str:
    if want == "gpu" or (want == "auto" and caps.get("nvenc")):
        return "nvenc" if caps.get("nvenc") else "x264"
    return "x264"


def _render_edl(e: dict, out_dir: Path, name: str, caps: dict, d: dict, enc: str, lang: str) -> dict:
    edl_path = out_dir / "edl" / f"{name}.json"
    write_json(edl_path, e)
    tr = _transcripts(e, out_dir, lang)
    if e.get("captions", {}).get("enabled") and not tr:
        e["captions"]["enabled"] = False
    luts = ensure_luts(d["luts"])
    video = out_dir / f"{name}.mp4"
    render.render(e, video, out_dir / f".work_{name}", caps, d["sfx"], luts[e["style"]], tr, enc)
    item = {"video": str(video), "edl": str(edl_path), "style": e["style"], "format": e["format"],
            "duration": e["duration"], "music": (e.get("music") or {}).get("path")}
    _register(out_dir, item)
    return item


def cmd_avto(a) -> None:
    d = ensure_workspace()
    caps = capabilities()
    ensure_sfx(d["sfx"])
    styles = resolve_styles(a.uslub)
    fmts = [f.strip() for f in a.format.split(",")]
    for f in fmts:
        if f not in FORMATS:
            sys.exit(f"Noma'lum format {f}. Mavjud: {', '.join(FORMATS)}")
    enc = _encoder(caps, a.tezlik)
    projects = _projects(d, a.loyiha)
    if not projects:
        log(f"Yangi loyiha yo'q. Videolarni shu yerga tashlang: {d['yuklash']}")
        return
    tracks = music.library(d["musiqa"])
    if not tracks:
        warn("Musiqa yo'q — video faqat tabiiy ovoz + SFX bilan chiqadi.")
    last_page = None
    for project in projects:
        out_dir = d["variantlar"] / project.name
        log(f"=== Loyiha: {project.name} ===")
        an = _analysis(project, out_dir, caps)
        if not an:
            continue
        _summary(project, out_dir, an)
        mode = a.rejim if a.rejim != "auto" else edlmod.choose_mode(an)
        log(f"Rejim: {mode}")
        used: set[str] = set()
        seed0 = zlib.crc32(project.name.encode()) % 10000
        for k, style in enumerate(styles):
            import random
            rnd = random.Random(seed0 + k)
            target = a.davomiylik or (30.0 if mode == "reel" else None)
            track = None
            if a.musiqa:
                track = music.analyze_track(Path(a.musiqa))
                track["path"] = str(Path(a.musiqa).resolve())
            elif tracks:
                track = music.choose(tracks, STYLES[style]["music_moods"], target or 30.0, rnd, used)
            if track:
                used.add(track["path"])
            for fmt in fmts:
                if mode == "intervyu":
                    e = edlmod.build_interview(an, style, fmt, target, track, seed0 + k, a.sarlavha)
                else:
                    e = edlmod.build_reel(an, style, fmt, target, track, seed0 + k, a.sarlavha)
                if a.matn:
                    e["captions"]["enabled"] = True
                e["captions"]["language"] = a.til
                name = f"{k + 1}_{style}_{fmt.replace(':', 'x')}"
                print(edlmod.describe(e))
                _render_edl(e, out_dir, name, caps, d, enc, a.til)
        last_page = out_dir / "korib_chiqish.html"
        log(f"Tayyor: {last_page}")
    if last_page and not a.ochma:
        webbrowser.open(last_page.as_uri())


def cmd_render(a) -> None:
    d = ensure_workspace()
    caps = capabilities()
    ensure_sfx(d["sfx"])
    p = Path(a.edl).resolve()
    e = read_json(p)
    if not e:
        sys.exit(f"EDL o'qilmadi: {p}")
    if e["style"] not in STYLES or e["format"] not in FORMATS:
        sys.exit("EDL da noto'g'ri style yoki format.")
    # Segment boshlanish vaqtlarini qayta hisoblash (Claude tahrir qilgan bo'lishi mumkin)
    t = 0.0
    for s in e["segments"]:
        s["start"] = round(t, 3)
        t += s["dur"]
    e["duration"] = round(t, 3)
    out_dir = p.parent.parent if p.parent.name == "edl" else p.parent
    name = a.nomi or p.stem
    item = _render_edl(e, out_dir, name, caps, d, _encoder(caps, a.tezlik), e.get("captions", {}).get("language", "uz"))
    log(f"Tayyor: {item['video']}")
    log(f"Ko'rib chiqish: {out_dir / 'korib_chiqish.html'}")


def cmd_tasdiq(a) -> None:
    d = ensure_workspace()
    out_dir = d["variantlar"] / a.loyiha
    items = read_json(_variants_file(out_dir), []) or []
    if not 1 <= a.n <= len(items):
        sys.exit(f"Variant raqami 1..{len(items)} oralig'ida bo'lishi kerak.")
    src = Path(items[a.n - 1]["video"])
    dest = d["tasdiq"] / f"{a.loyiha}__{src.name}"
    shutil.copy2(src, dest)
    log(f"Tasdiqlandi: {dest}")


def cmd_uslublar(a) -> None:
    for k, v in STYLES.items():
        print(f"  {k:24s} {v['nomi']} — {v['tavsif']}")
    print("\n  Formatlar:", ", ".join(FORMATS))


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="amerika", description="Amerika uslubida avtomatik montaj")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("sozla", help="birinchi sozlash va tekshiruv").set_defaults(fn=cmd_sozla)

    p = sub.add_parser("avto", help="to'liq avtomatik montaj")
    p.add_argument("loyiha", nargs="*", help="01_YUKLASH ichidagi papka nomi yoki yo'l (bo'sh = yangilari)")
    p.add_argument("--rejim", default="auto", choices=["auto", "reel", "intervyu"])
    p.add_argument("--uslub", default=None, help="vergul bilan yoki 'hammasi' (standart: 3 ta asosiy)")
    p.add_argument("--format", default="9:16", help="9:16,4:5,1:1,16:9 (vergul bilan bir nechta)")
    p.add_argument("--davomiylik", type=float, default=None, help="soniya (reel standart 30)")
    p.add_argument("--sarlavha", default=None, help="boshida chiqadigan sarlavha matni")
    p.add_argument("--musiqa", default=None, help="aniq musiqa fayli")
    p.add_argument("--matn", action="store_true", help="subtitr qo'shish (faster-whisper)")
    p.add_argument("--til", default="uz", help="nutq tili: uz, ru, en, auto")
    p.add_argument("--tezlik", default="auto", choices=["auto", "gpu", "cpu"])
    p.add_argument("--ochma", action="store_true", help="tugagach brauzerni ochmaslik")
    p.set_defaults(fn=cmd_avto)

    p = sub.add_parser("tahlil", help="faqat tahlil + kadrlar varag'i")
    p.add_argument("loyiha", nargs="*")
    p.add_argument("--matn", action="store_true")
    p.add_argument("--til", default="uz")
    p.set_defaults(fn=cmd_tahlil)

    p = sub.add_parser("render", help="EDL json ni render qilish")
    p.add_argument("edl")
    p.add_argument("--nomi", default=None)
    p.add_argument("--tezlik", default="auto", choices=["auto", "gpu", "cpu"])
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("tasdiq", help="variantni tasdiqlash")
    p.add_argument("loyiha")
    p.add_argument("n", type=int)
    p.set_defaults(fn=cmd_tasdiq)

    sub.add_parser("uslublar").set_defaults(fn=cmd_uslublar)

    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except RuntimeError as e:
        sys.exit(str(e))
