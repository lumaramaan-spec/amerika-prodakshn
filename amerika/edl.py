"""Avtomatik montajchi: tahlil natijalaridan EDL (montaj qarorlari ro'yxati) tuzadi.

EDL — oddiy JSON. Claude uni o'qib, kadrlarni ko'rib, qo'lda yaxshilashi mumkin,
keyin `python -m amerika render edl.json` bilan qayta render qilinadi.
"""
from __future__ import annotations

import random
from pathlib import Path

from .sfx import SFX_SYNC
from .styles import STYLES


def _beat_grid(track: dict | None, target: float) -> tuple[list[float], float]:
    """Kesim nuqtalari uchun bitlar (video vaqt o'qida) va musiqa boshlanish nuqtasi."""
    if track and len(track.get("beats", [])) > 8:
        beats = track["beats"]
        period = 60.0 / track["bpm"]
        drop = track.get("drop") or 0.0
        start = 0.0
        # Hook 1 takt (4 bit), drop ikkinchi kadrda "portlaydi"
        if drop > 4 * period and drop - 4 * period + target <= track["duration"]:
            start = drop - 4 * period
        elif beats:
            start = beats[0]
        start = min((b for b in beats if b >= start - 1e-3), default=start)
        grid = [b - start for b in beats if b >= start - 1e-3 and b - start <= target + 8 * period]
        return grid, start
    period = 0.6
    return [i * period for i in range(int((target + 6) / period))], 0.0


def _pool(analysis: dict[str, dict]) -> list[dict]:
    pool = []
    order = {p: i for i, p in enumerate(analysis)}
    for path, a in analysis.items():
        for c in a["candidates"]:
            pool.append({**c, "clip": path, "clip_i": order[path], "fps": a["info"]["fps"],
                         "clip_dur": a["info"]["duration"]})
    return pool


def _select(pool: list[dict], n: int, rnd: random.Random, variety: float) -> list[dict]:
    chosen: list[dict] = []
    uses: dict[str, int] = {}
    # Kichik tasodif — har xil variantlarda boshqa kadrlar ham chiqishi uchun
    ranked = sorted(pool, key=lambda c: c["score"] + rnd.uniform(0, variety), reverse=True)
    for _ in range(n):
        best, best_s = None, -1e9
        for c in ranked:
            if any(o["clip"] == c["clip"] and not (c["out"] <= o["in"] or c["in"] >= o["out"]) for o in chosen):
                continue
            s = c["score"] - 0.06 * uses.get(c["clip"], 0)
            if s > best_s:
                best, best_s = c, s
        if best is None:
            break
        chosen.append(best)
        uses[best["clip"]] = uses.get(best["clip"], 0) + 1
    return chosen


def auto_gamma(bright: float | None, target: float = 0.42) -> float:
    """Qorong'i manbani me'yoriy yorug'likka ko'taradi (grade'dan OLDIN)."""
    import math
    if not bright or bright <= 0.01 or bright >= 0.99:
        return 1.0
    g = math.log(bright) / math.log(target)
    return round(min(2.2, max(0.85, g)), 3)


def _overlap(a: float, b: float, used: list[tuple[float, float]]) -> float:
    return sum(max(0.0, min(b, y) - max(a, x)) for x, y in used)


def _fit(c: dict, d: float, allow_slow: bool,
         used: list[tuple[float, float]] | None = None) -> tuple[float, float]:
    """Nomzod bo'lakdan d soniyalik qism tanlaydi: (in, speed).

    Shu klipdan oldin ishlatilgan joylar (used) bilan ustma-ust tushmaslikka harakat qiladi —
    bir kadr ikki marta ko'rinmasligi kerak.
    """
    used = used or []
    length = c["out"] - c["in"]
    speed = 1.0
    if allow_slow and c["fps"] >= 50:
        speed = 0.5
    need = d * speed
    lo_lim, hi_lim = 0.15, max(0.3, c["clip_dur"] - 0.15)
    if hi_lim - lo_lim < need and c["fps"] >= 50:
        speed = max(0.5, (hi_lim - lo_lim) / d)
        need = d * speed
    center = c["in"] + max(0.0, length - need) / 2
    opts = [center, c["in"], c["out"] - need, c["in"] - need / 2, c["out"] - need / 2]
    opts += [lo_lim + k * 0.25 for k in range(int((hi_lim - lo_lim) / 0.25) + 1)]
    best, best_cost = center, 1e9
    for o in opts:
        o = min(max(lo_lim, o), max(lo_lim, hi_lim - need))
        inside = _overlap(o, o + need, [(c["in"], c["out"])])
        cost = 3.0 * _overlap(o, o + need, used) + (need - inside) * 0.5 + abs(o - center) * 0.02
        if cost < best_cost:
            best, best_cost = o, cost
    return round(max(0.0, best), 3), speed


def _split_pool(pool: list[dict], sub_len: float) -> list[dict]:
    """Uzun nomzodlarni kesim uzunligiga mos mayda bo'laklarga bo'lish (tez montaj uchun)."""
    out = []
    for c in pool:
        L = c["out"] - c["in"]
        k = max(1, int(L // sub_len))
        for j in range(k):
            out.append({**c, "in": round(c["in"] + j * L / k, 3), "out": round(c["in"] + (j + 1) * L / k, 3)})
    return out


def build_reel(analysis: dict[str, dict], style: str, fmt: str, target: float,
               track: dict | None, seed: int, title: str | None = None) -> dict:
    st = STYLES[style]
    rnd = random.Random(seed)
    grid, mstart = _beat_grid(track, target)

    # 1) Kesim vaqtlari: uslub tempiga ko'ra bitlar bo'yicha
    pattern = st["beats_per_shot"]
    cuts = [0.0]
    bi, k = 0, 0
    hook_beats = 4 if track else 4
    while True:
        step = hook_beats if k == 0 else pattern[(k - 1) % len(pattern)]
        if bi + step >= len(grid):
            break
        bi += step
        cuts.append(grid[bi])
        k += 1
        if grid[bi] >= target - 0.3:
            break
    if len(cuts) < 3:
        cuts = [i * 2.0 for i in range(int(target / 2) + 1)]
    durs = [round(b - a, 3) for a, b in zip(cuts[:-1], cuts[1:]) if b - a > 0.2]

    # 2) Kadrlarni tanlash: hook (eng zo'ri) + jarayon (xronologik) + final (qahramon kadr)
    pool = _pool(analysis)
    if not pool:
        raise SystemExit("Yaroqli kadr topilmadi (videolar juda qisqa yoki qorong'i).")
    # Material kam bo'lsa — videoni qisqartiramiz (bir kadrni takrorlash havaskorlik)
    avail = sum(c["out"] - c["in"] for c in pool)
    while len(durs) > 4 and sum(durs) > avail * 0.85:
        durs.pop(-2)
    med = sorted(durs)[len(durs) // 2]
    pool = _split_pool(pool, max(1.0, med * 1.3))
    picks = _select(pool, len(durs), rnd, variety=0.04)
    if len(picks) < len(durs):  # baribir kam bo'lsa — eng yaxshilaridan, boshqa joyidan
        extra = sorted(pool, key=lambda c: c["score"], reverse=True)
        while len(picks) < len(durs):
            picks.append(extra[len(picks) % len(extra)])
    # Hook: eng yaxshi; final: qolganlar ichida eng yaxshi; o'rtasi — voqea tartibida
    hook, hero = picks[0], (picks[1] if len(picks) > 1 else picks[0])
    middle = sorted(picks[2:], key=lambda c: (c["clip_i"], c["in"]))
    ordered = [hook] + middle + ([hero] if len(picks) > 1 else [])

    segments = []
    used: dict[str, list[tuple[float, float]]] = {}
    t = 0.0
    for i, (c, d) in enumerate(zip(ordered, durs)):
        hero_shot = (i == len(durs) - 1) or (i == 0)
        u = used.setdefault(c["clip"], [])
        tin, speed = _fit(c, d, st["slowmo_hero"] and hero_shot, u)
        u.append((tin, tin + d * speed))
        cx = 0.5 + (c["cx"] - 0.5) * 0.8
        segments.append({
            "video": c["clip"], "in": tin, "dur": d, "speed": speed, "crop_x": round(cx, 3),
            "label": "hook" if i == 0 else ("final" if i == len(durs) - 1 else "jarayon"),
            "gamma": auto_gamma(c.get("bright")),
            "flash": False, "start": round(t, 3),
        })
        t += d
    total = round(t, 3)

    # 3) Ovoz effektlari: me'yorida (professional — har kesimga emas)
    sfx = []
    last = -10.0
    for i, s in enumerate(segments[1:], 1):
        at = s["start"]
        if at - last < 1.2:
            continue
        if i == 1 and track:
            sfx.append({"kind": "riser", "at": at, "gain_db": -12})
            sfx.append({"kind": "impact", "at": at, "gain_db": -6})
            s["flash"] = st["flash_cuts"]
            last = at
        elif i == len(segments) - 1:
            sfx.append({"kind": "hit", "at": at, "gain_db": -8})
            s["flash"] = st["flash_cuts"]
            last = at
        elif rnd.random() < st["sfx_density"]:
            kind = "whoosh" if rnd.random() < 0.75 else "hit"
            sfx.append({"kind": kind, "at": at, "gain_db": -10 if kind == "whoosh" else -11})
            s["flash"] = st["flash_cuts"] and kind == "hit"
            last = at

    titles = []
    if title:
        titles.append({"text": title, "start": 0.25, "end": min(segments[0]["dur"], 3.0) - 0.1, "kind": "title"})

    return {
        "version": 1, "mode": "reel", "style": style, "format": fmt, "fps": 30,
        "duration": total,
        "music": ({"path": track["path"], "start": round(mstart, 3), "gain_db": st["music_gain_db"],
                   "bpm": track["bpm"]} if track else None),
        "nat_gain_db": st["nat_gain_db"], "voice": False,
        "segments": segments, "sfx": sfx, "titles": titles,
        "captions": {"enabled": False, "language": "uz"},
    }


def build_interview(analysis: dict[str, dict], style: str, fmt: str, target: float | None,
                    track: dict | None, seed: int, title: str | None = None,
                    transcripts: dict[str, list] | None = None) -> dict:
    st = STYLES[style]
    rnd = random.Random(seed)
    main = max(analysis, key=lambda p: analysis[p]["speech_ratio"] * analysis[p]["info"]["duration"])
    a = analysis[main]
    tr = (transcripts or {}).get(main)
    speech = [[s["start"], s["end"]] for s in tr] if tr else a["speech"]
    if not speech:
        speech = [[0.0, a["info"]["duration"]]]

    # A-roll: nutq bo'laklari, pauzalarni qisqartirish (jump-cut), nafas uchun ozgina joy
    pad = 0.15
    parts: list[list[float]] = []
    for s, e in speech:
        s, e = max(0.0, s - pad), min(a["info"]["duration"], e + pad)
        if parts and s - parts[-1][1] < 0.25:
            parts[-1][1] = e
        else:
            parts.append([s, e])
    if target:
        acc, keep = 0.0, []
        for p in parts:
            if acc >= target:
                break
            keep.append(p)
            acc += p[1] - p[0]
        parts = keep

    broll = [c for c in _pool({k: v for k, v in analysis.items() if k != main})]
    broll.sort(key=lambda c: c["score"], reverse=True)
    used: list[dict] = []

    def next_broll(d: float) -> dict | None:
        for c in broll:
            if c in used or c["out"] - c["in"] < min(d, 1.5):
                continue
            used.append(c)
            return c
        return None

    segments = []
    t = 0.0
    since_broll = 0.0
    for s, e in parts:
        pos = s
        while pos < e - 0.05:
            remain = e - pos
            if broll and since_broll > 5.0 and remain > 2.0:
                d = min(remain, rnd.uniform(2.2, 3.5))
                c = next_broll(d)
                if c:
                    tin, _ = _fit(c, d, False, [])
                    segments.append({"video": c["clip"], "in": tin, "dur": round(d, 3), "speed": 1.0,
                                     "crop_x": round(0.5 + (c["cx"] - 0.5) * 0.8, 3),
                                     "audio": main, "audio_in": round(pos, 3), "label": "b-roll",
                                     "gamma": auto_gamma(c.get("bright")),
                                     "flash": False, "start": round(t, 3)})
                    t += d
                    pos += d
                    since_broll = 0.0
                    continue
            d = min(remain, 6.0 if broll else remain)
            segments.append({"video": main, "in": round(pos, 3), "dur": round(d, 3), "speed": 1.0,
                             "crop_x": 0.5, "label": "intervyu", "flash": False,
                             "gamma": auto_gamma(a.get("mean_bright")), "start": round(t, 3)})
            t += d
            pos += d
            since_broll += d

    sfx = [{"kind": "whoosh", "at": 0.2, "gain_db": -14}] if title else []
    titles = [{"text": title, "start": 0.3, "end": 3.2, "kind": "lower"}] if title else []
    return {
        "version": 1, "mode": "intervyu", "style": style, "format": fmt, "fps": 30,
        "duration": round(t, 3),
        "music": ({"path": track["path"], "start": 0.0, "gain_db": st["music_gain_db"] - 4,
                   "bpm": track["bpm"]} if track else None),
        "nat_gain_db": 0, "voice": True, "speech_clip": main,
        "segments": segments, "sfx": sfx, "titles": titles,
        "captions": {"enabled": True, "language": "uz"},
    }


def sfx_offsets(edl: dict) -> list[tuple[str, float, float]]:
    """(tur, fayl boshlanish vaqti, gain) — effekt zarbasi kesimga to'g'ri tushadi."""
    out = []
    for s in edl.get("sfx", []):
        start = s["at"] - SFX_SYNC.get(s["kind"], 0.0)
        out.append((s["kind"], max(0.0, start), s.get("gain_db", -10)))
    return out


def choose_mode(analysis: dict[str, dict]) -> str:
    best = max(analysis.values(), key=lambda a: a["speech_ratio"] * a["info"]["duration"])
    return "intervyu" if best["speech_ratio"] > 0.45 and best["info"]["duration"] > 20 else "reel"


def describe(edl: dict) -> str:
    lines = [f"Uslub: {edl['style']} | format {edl['format']} | {edl['duration']:.1f}s | rejim {edl['mode']}"]
    for i, s in enumerate(edl["segments"]):
        lines.append(f"  {i:02d} {s['start']:6.2f}s  {Path(s['video']).name}  in={s['in']:.2f}  "
                     f"dur={s['dur']:.2f}  x{s['speed']}  [{s['label']}]")
    return "\n".join(lines)
