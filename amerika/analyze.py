"""Videolarni "ko'rish": har bir kadrning sifati, harakati, sahna almashinuvi, ovoz, nutq.

Natija: har bir klip uchun nomzod bo'laklar (windows) va ball, hamda Claude ko'rishi
uchun kontakt-varaqlar (kadrlar to'plami JPG).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from .probe import probe
from .util import ffmpeg_bin, fmt_time, log, read_json, warn, write_json

AN_FPS = 4.0          # tahlil uchun soniyasiga kadr
AUDIO_SR = 16000


def hdr_filter(info: dict, zscale_ok: bool) -> str:
    """S24 Ultra HDR10+/HLG videolarini oddiy SDR (Rec.709) ga o'tkazish."""
    if not info.get("hdr"):
        return ""
    if not zscale_ok:
        return ""
    return ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
            "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def _read_frames(path: Path, w: int, h: int, pre: str, fps: float, gray: bool = True) -> np.ndarray:
    pix = "gray" if gray else "rgb24"
    ch = 1 if gray else 3
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(path),
           "-vf", f"{pre}fps={fps},scale={w}:{h}:flags=area,format={pix}",
           "-f", "rawvideo", "-pix_fmt", pix, "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    n = len(raw) // (w * h * ch)
    arr = np.frombuffer(raw[: n * w * h * ch], dtype=np.uint8)
    return arr.reshape(n, h, w) if gray else arr.reshape(n, h, w, 3)


def _read_audio(path: Path) -> np.ndarray:
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(path),
           "-vn", "-ac", "1", "-ar", str(AUDIO_SR), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def _norm(v: np.ndarray) -> np.ndarray:
    if len(v) == 0:
        return v
    lo, hi = np.percentile(v, 5), np.percentile(v, 95)
    return np.clip((v - lo) / (hi - lo + 1e-9), 0, 1)


def frame_metrics(frames: np.ndarray) -> dict[str, np.ndarray]:
    f = frames.astype(np.float32)
    n = len(f)
    lap = (-4 * f[:, 1:-1, 1:-1] + f[:, :-2, 1:-1] + f[:, 2:, 1:-1] + f[:, 1:-1, :-2] + f[:, 1:-1, 2:])
    sharp = lap.reshape(n, -1).var(axis=1)
    bright = f.reshape(n, -1).mean(axis=1) / 255.0
    contrast = f.reshape(n, -1).std(axis=1) / 255.0
    diff = np.zeros(n, dtype=np.float32)
    cut = np.zeros(n, dtype=np.float32)
    if n > 1:
        diff[1:] = np.abs(f[1:] - f[:-1]).reshape(n - 1, -1).mean(axis=1) / 255.0
        hist = np.stack([np.histogram(x, bins=32, range=(0, 255))[0] for x in frames]).astype(np.float32)
        hist /= hist.sum(axis=1, keepdims=True) + 1e-9
        cut[1:] = 0.5 * np.abs(hist[1:] - hist[:-1]).sum(axis=1)
    # Diqqat markazi (gorizontal): detal * harakat og'irligi -> vertikal kadr uchun aqlli kesish
    gx = np.abs(np.diff(f, axis=2))[:, :-1, :]
    gy = np.abs(np.diff(f, axis=1))[:, :, :-1]
    grad = gx + gy
    mot = np.zeros_like(grad)
    if n > 1:
        mot[1:] = np.abs(f[1:, :-1, :-1] - f[:-1, :-1, :-1])
    weight = grad * 0.5 + mot * 2.0
    col = weight.sum(axis=1)
    xs = np.linspace(0, 1, col.shape[1])
    cx = (col * xs).sum(axis=1) / (col.sum(axis=1) + 1e-9)
    return {"sharp": sharp, "bright": bright, "contrast": contrast, "motion": diff, "cut": cut, "cx": cx}


def audio_metrics(audio: np.ndarray, n_frames: int) -> dict[str, np.ndarray]:
    hop = int(AUDIO_SR / AN_FPS)
    rms = np.zeros(n_frames, dtype=np.float32)
    onset = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = audio[i * hop:(i + 1) * hop]
        if len(seg):
            rms[i] = float(np.sqrt(np.mean(seg ** 2)))
    db = 20 * np.log10(rms + 1e-5)
    onset[1:] = np.clip(np.diff(db), 0, None)
    return {"rms_db": db, "onset": onset}


def detect_speech(audio: np.ndarray) -> list[list[float]]:
    """Oddiy energiya + nutq diapazoni asosidagi VAD (whisper bo'lmasa)."""
    if len(audio) < AUDIO_SR:
        return []
    win = int(0.03 * AUDIO_SR)
    n = len(audio) // win
    fr = audio[: n * win].reshape(n, win)
    spec = np.abs(np.fft.rfft(fr * np.hanning(win), axis=1))
    freqs = np.fft.rfftfreq(win, 1 / AUDIO_SR)
    band = spec[:, (freqs > 250) & (freqs < 3500)].sum(axis=1)
    total = spec.sum(axis=1) + 1e-9
    e = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-6)
    floor = np.percentile(e, 15)
    voiced = (e > floor + 12) & (band / total > 0.55)
    segs, start = [], None
    for i, v in enumerate(voiced):
        t = i * 0.03
        if v and start is None:
            start = t
        elif not v and start is not None:
            segs.append([start, t])
            start = None
    if start is not None:
        segs.append([start, n * 0.03])
    merged: list[list[float]] = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < 0.35:
            merged[-1][1] = s[1]
        else:
            merged.append(list(s))
    return [[round(a, 2), round(b, 2)] for a, b in merged if b - a >= 0.5]


def candidates(m: dict, duration: float, win_s=(1.5, 4.0)) -> list[dict]:
    """Klipni bo'laklarga bo'lib, har biriga professional "yaroqlilik" ball beradi."""
    n = len(m["sharp"])
    if n == 0:
        return []
    sharp = _norm(np.log1p(m["sharp"]))
    motion = m["motion"]
    # Harakat: o'rtacha harakat yaxshi (ish jarayoni), juda katta = silkinish
    mot_n = np.clip(motion / 0.04, 0, 2.5)
    mot_score = np.where(mot_n < 1.2, mot_n / 1.2, np.clip(1 - (mot_n - 1.2) / 1.3, 0, 1))
    expo = 1 - np.clip(np.abs(m["bright"] - 0.45) / 0.4, 0, 1)
    contr = np.clip(m["contrast"] / 0.22, 0, 1)
    shake = np.zeros(n)
    if n > 3:
        d = np.abs(np.diff(motion, prepend=motion[0]))
        shake = np.clip(np.convolve(d, np.ones(4) / 4, mode="same") / 0.02, 0, 1)
    onset = _norm(m.get("onset", np.zeros(n)))
    frame_score = (0.34 * sharp + 0.22 * mot_score + 0.16 * expo + 0.10 * contr
                   + 0.08 * onset - 0.25 * shake)
    # Juda qorong'i kadrlarda shovqin "tiniqlik" bo'lib ko'rinadi — qattiq jarima
    frame_score = frame_score - 0.6 * np.clip((0.16 - m["bright"]) / 0.16, 0, 1) * 1.0
    frame_score = frame_score - 0.3 * np.clip((m["bright"] - 0.88) / 0.12, 0, 1)

    # Sahna chegaralari
    cuts = [0] + [i for i in range(1, n) if m["cut"][i] > 0.35] + [n]
    out = []
    step = int(win_s[1] * AN_FPS)
    for a, b in zip(cuts[:-1], cuts[1:]):
        # Kadr boshidagi/oxiridagi 0.3s ni tashlaymiz (kamera yoqish/o'chirish)
        a2, b2 = a + 1, b - 1
        if b2 - a2 < win_s[0] * AN_FPS:
            continue
        i = a2
        while i < b2:
            j = min(b2, i + step)
            if (j - i) >= win_s[0] * AN_FPS:
                sc = float(frame_score[i:j].mean())
                out.append({
                    "in": round(i / AN_FPS, 2), "out": round(min(duration, j / AN_FPS), 2),
                    "score": round(sc, 4),
                    "sharp": round(float(sharp[i:j].mean()), 3),
                    "motion": round(float(motion[i:j].mean()), 4),
                    "shake": round(float(shake[i:j].mean()), 3),
                    "bright": round(float(m["bright"][i:j].mean()), 3),
                    "cx": round(float(np.median(m["cx"][i:j])), 3),
                })
            i = j
    return out


def contact_sheet(path: Path, info: dict, out: Path, pre: str, every: float = 2.0, max_n: int = 24) -> None:
    from PIL import Image, ImageDraw

    dur = max(0.1, info["duration"])
    every = max(every, dur / max_n)
    w = 320
    h = int(round(w * info["height"] / info["width"] / 2) * 2)
    frames = _read_frames(path, w, h, pre, 1.0 / every, gray=False)[:max_n]
    if len(frames) == 0:
        return
    cols = 6 if info["width"] >= info["height"] else 8
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 18)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for k, fr in enumerate(frames):
        x, y = (k % cols) * w, (k // cols) * (h + 18)
        sheet.paste(Image.fromarray(fr), (x, y + 18))
        d.text((x + 4, y + 3), fmt_time(k * every), fill=(255, 200, 80))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=85)


def analyze_clip(path: Path, cache_dir: Path, zscale_ok: bool, sheets: bool = True) -> dict:
    cache = cache_dir / (path.stem + ".json")
    mtime = path.stat().st_mtime
    old = read_json(cache)
    if old and old.get("mtime") == mtime and old.get("v") == 4:
        return old
    info = probe(path)
    pre = hdr_filter(info, zscale_ok)
    if info["hdr"] and not zscale_ok:
        warn(f"{path.name}: HDR video, lekin FFmpeg'da zscale yo'q — ranglar xira chiqishi mumkin. "
             "Gyan.FFmpeg (full) o'rnating yoki telefonda HDR10+ ni o'chiring.")
    land = info["width"] >= info["height"]
    w, h = (160, 90) if land else (90, 160)
    frames = _read_frames(path, w, h, pre, AN_FPS)
    m = frame_metrics(frames) if len(frames) else {k: np.zeros(0) for k in ("sharp", "bright", "contrast", "motion", "cut", "cx")}
    speech: list = []
    if info["has_audio"]:
        audio = _read_audio(path)
        m.update(audio_metrics(audio, len(m["sharp"])))
        speech = detect_speech(audio)
    cands = candidates(m, info["duration"])
    res = {
        "v": 4, "mtime": mtime, "info": info, "candidates": cands, "speech": speech,
        "speech_ratio": round(sum(b - a for a, b in speech) / max(1.0, info["duration"]), 3),
        "mean_bright": round(float(m["bright"].mean()), 3) if len(m["bright"]) else 0.42,
        "best_score": max((c["score"] for c in cands), default=0.0),
        "contact_sheet": None,
    }
    if sheets:
        cs = cache_dir / "kadrlar" / (path.stem + ".jpg")
        try:
            contact_sheet(path, info, cs, pre)
            res["contact_sheet"] = str(cs)
        except Exception as e:  # Pillow bo'lmasa ham ishlayversin
            warn(f"kontakt-varaq yaratilmadi: {e}")
    write_json(cache, res)
    return res


def analyze_folder(clips: list[Path], cache_dir: Path, zscale_ok: bool) -> dict[str, dict]:
    out = {}
    for i, c in enumerate(clips, 1):
        log(f"Tahlil {i}/{len(clips)}: {c.name}")
        try:
            out[str(c)] = analyze_clip(c, cache_dir, zscale_ok)
        except Exception as e:
            warn(f"{c.name} o'tkazib yuborildi: {e}")
    return out
