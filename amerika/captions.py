"""Subtitr va sarlavhalar: faster-whisper (bepul, offline) bilan nutqni matnga, keyin ASS uslubli subtitr.

faster-whisper ixtiyoriy: o'rnatilmagan bo'lsa subtitrsiz ishlaydi.
O'rnatish:  pip install faster-whisper
"""
from __future__ import annotations

from pathlib import Path

from .util import log, read_json, warn, write_json


def transcribe(clip: Path, cache_dir: Path, language: str = "uz", model_size: str = "small") -> list | None:
    cache = cache_dir / (clip.stem + f".matn.{language}.json")
    old = read_json(cache)
    if old and old.get("mtime") == clip.stat().st_mtime:
        return old["segments"]
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        warn("faster-whisper o'rnatilmagan — subtitr qo'shilmaydi (pip install faster-whisper).")
        return None
    log(f"Nutqni matnga o'girish ({language}): {clip.name} — birinchi marta model yuklanadi...")
    device, ctype = "cpu", "int8"
    try:
        import ctranslate2  # type: ignore
        if ctranslate2.get_cuda_device_count() > 0:
            device, ctype = "cuda", "float16"
    except Exception:
        pass
    try:
        model = WhisperModel(model_size, device=device, compute_type=ctype)
    except Exception:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(clip), language=None if language == "auto" else language,
                               word_timestamps=True, vad_filter=True)
    out = []
    for s in segs:
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "words": [{"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word.strip()}
                              for w in (s.words or [])]})
    write_json(cache, {"mtime": clip.stat().st_mtime, "segments": out})
    return out


def _ts(t: float) -> str:
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _esc(s: str) -> str:
    return s.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def map_words(edl: dict, transcripts: dict[str, list]) -> list[dict]:
    """Manba vaqtidagi so'zlarni tayyor video vaqtiga ko'chiradi."""
    words = []
    for seg in edl["segments"]:
        src = seg.get("audio", seg["video"])
        tr = transcripts.get(src)
        if not tr:
            continue
        a_in = seg.get("audio_in", seg["in"])
        sp = seg.get("speed", 1.0) if "audio" not in seg else 1.0
        a_out = a_in + seg["dur"] * sp
        for s in tr:
            for w in s["words"]:
                mid = (w["start"] + w["end"]) / 2
                if a_in <= mid < a_out:
                    ws = seg["start"] + (max(w["start"], a_in) - a_in) / sp
                    we = seg["start"] + (min(w["end"], a_out) - a_in) / sp
                    words.append({"start": ws, "end": max(we, ws + 0.08), "word": w["word"]})
    return words


def build_ass(edl: dict, size: tuple[int, int], style_cfg: dict, words: list[dict], out: Path,
              uppercase: bool = False) -> Path:
    W, H = size
    vertical = H > W
    fs = int(H * (0.042 if vertical else 0.055) * style_cfg.get("size", 1.0))
    mv = int(H * (0.24 if vertical else 0.08))
    font = style_cfg.get("font", "Montserrat ExtraBold")
    prim, acc = style_cfg.get("primary", "&H00FFFFFF"), style_cfg.get("accent", "&H0000C8FF")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{fs},{prim},{acc},&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,{max(3, fs // 18)},1,2,60,60,{mv},1
Style: Title,{font},{int(fs * 1.9)},{prim},{acc},&H00101010,&H00000000,-1,0,0,0,100,100,4,0,1,{max(3, fs // 14)},0,5,80,80,0,1
Style: Lower,{font},{int(fs * 1.05)},{prim},{acc},&H00101010,&H90000000,-1,0,0,0,100,100,2,0,1,3,1,1,{int(W * 0.07)},60,{int(H * 0.30 if vertical else H * 0.12)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for t in edl.get("titles", []):
        txt = _esc(t["text"].upper())
        if t.get("kind") == "lower":
            ev.append(f"Dialogue: 1,{_ts(t['start'])},{_ts(t['end'])},Lower,,0,0,0,,"
                      f"{{\\fad(250,250)\\move({int(W * 0.04)},{int(H * (0.60 if vertical else 0.88))},"
                      f"{int(W * 0.07)},{int(H * (0.60 if vertical else 0.88))},0,300)\\an1}}{txt}")
        else:
            ev.append(f"Dialogue: 1,{_ts(t['start'])},{_ts(t['end'])},Title,,0,0,0,,"
                      f"{{\\fad(180,250)\\t(0,2500,\\fsp10)}}{txt}")
    # Subtitr: 1-3 so'zdan bo'laklar; joriy so'z urg'u rangida (reels uslubi)
    chunk: list[dict] = []
    chunks = []
    for w in words:
        if chunk and (len(chunk) >= 3 or w["start"] - chunk[-1]["end"] > 0.45 or w["end"] - chunk[0]["start"] > 1.6):
            chunks.append(chunk)
            chunk = []
        chunk.append(w)
    if chunk:
        chunks.append(chunk)
    for c in chunks:
        for j, w in enumerate(c):
            end = c[j + 1]["start"] if j + 1 < len(c) else w["end"] + 0.12
            parts = []
            for k, x in enumerate(c):
                txt = _esc(x["word"].upper() if uppercase else x["word"])
                parts.append(f"{{\\c{acc}}}{txt}{{\\c{prim}}}" if k == j else txt)
            ev.append(f"Dialogue: 0,{_ts(w['start'])},{_ts(end)},Cap,,0,0,0,,{' '.join(parts)}")
    out.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")
    return out
