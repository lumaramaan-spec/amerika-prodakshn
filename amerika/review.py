"""Variantlarni ko'rib chiqish sahifasi (HTML) — brauzerda yonma-yon ko'rib, birini tasdiqlaysiz."""
from __future__ import annotations

import html
from pathlib import Path

from .styles import STYLES


def build_review(project_dir: Path, items: list[dict]) -> Path:
    cards = []
    for i, it in enumerate(items, 1):
        st = STYLES[it["style"]]
        vid = Path(it["video"]).name
        poster = Path(it["video"]).with_suffix(".jpg").name
        music = html.escape(Path(it["music"]).name) if it.get("music") else "musiqasiz"
        cards.append(f"""
  <div class="card">
    <div class="num">{i}</div>
    <video src="{html.escape(vid)}" poster="{html.escape(poster)}" controls preload="metadata" playsinline></video>
    <h2>{html.escape(st['nomi'])}</h2>
    <p>{html.escape(st['tavsif'])}</p>
    <p class="meta">{it['format']} · {it['duration']:.1f}s · {music}</p>
    <code>python -m amerika tasdiq "{html.escape(project_dir.name)}" {i}</code>
  </div>""")
    page = f"""<!DOCTYPE html>
<html lang="uz"><head><meta charset="utf-8">
<title>{html.escape(project_dir.name)} — variantlar</title>
<style>
 body{{background:#111;color:#eee;font-family:Segoe UI,Arial,sans-serif;margin:24px}}
 h1{{font-weight:800;letter-spacing:1px}} .grid{{display:flex;flex-wrap:wrap;gap:20px}}
 .card{{background:#1c1c1c;border-radius:10px;padding:14px;width:340px;position:relative}}
 .num{{position:absolute;top:8px;left:8px;background:#ffb000;color:#111;font-weight:800;border-radius:50%;
       width:30px;height:30px;display:flex;align-items:center;justify-content:center;z-index:2}}
 video{{width:100%;max-height:560px;background:#000;border-radius:6px}}
 h2{{margin:10px 0 4px;font-size:18px}} p{{margin:4px 0;color:#bbb;font-size:14px}}
 .meta{{color:#888}} code{{display:block;margin-top:8px;background:#000;padding:6px;border-radius:4px;
       font-size:12px;color:#ffb000;user-select:all}}
</style></head><body>
<h1>{html.escape(project_dir.name)}</h1>
<p>Variantlarni ko'ring. Yoqqanini tasdiqlash uchun Claude'ga "<b>N-variantni tasdiqlayman</b>" deng
 yoki pastdagi buyruqni ishga tushiring.</p>
<div class="grid">{''.join(cards)}
</div></body></html>"""
    out = project_dir / "korib_chiqish.html"
    out.write_text(page, encoding="utf-8")
    return out
