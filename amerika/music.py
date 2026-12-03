"""Musiqa kutubxonasi: temp (BPM), bitlar, "drop" nuqtasini aniqlash va uslubga mos trek tanlash."""
from __future__ import annotations

import random
import subprocess
from pathlib import Path

import numpy as np

from .util import AUDIO_EXT, ffmpeg_bin, list_media, log, read_json, write_json

SR = 22050
HOP = 512


def _load(path: Path) -> np.ndarray:
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(path),
           "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def analyze_track(path: Path) -> dict:
    y = _load(path)
    dur = len(y) / SR
    nfft = 2048
    n = max(0, 1 + (len(y) - nfft) // HOP)
    if n < 50:
        return {"path": str(path), "duration": dur, "bpm": 120.0, "beats": [], "drop": 0.0, "energy": []}
    idx = np.arange(nfft)[None, :] + HOP * np.arange(n)[:, None]
    win = np.hanning(nfft).astype(np.float32)
    mag = np.empty((n, nfft // 2 + 1), dtype=np.float32)
    for s in range(0, n, 2048):  # xotirani tejash
        mag[s:s + 2048] = np.abs(np.fft.rfft(y[idx[s:s + 2048]] * win, axis=1))
    logm = np.log1p(10 * mag)
    flux = np.clip(np.diff(logm, axis=0), 0, None).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux = flux - np.convolve(flux, np.ones(16) / 16, mode="same")
    flux = np.clip(flux, 0, None)
    flux /= flux.max() + 1e-9
    fps = SR / HOP

    # Temp: avtokorrelyatsiya, 70..170 BPM
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    lags = np.arange(len(ac))
    bpms = 60 * fps / np.maximum(lags, 1)
    mask = (bpms >= 70) & (bpms <= 170)
    weights = np.exp(-0.5 * (np.log2(bpms / 115.0) / 0.9) ** 2)
    best_lag = int(lags[mask][np.argmax((ac * weights)[mask])])
    bpm = 60 * fps / best_lag

    # Bit fazasi: setka bo'ylab onset yig'indisi maksimal bo'lgan siljish
    period = best_lag
    scores = [flux[p::period].sum() for p in range(period)]
    phase = int(np.argmax(scores))
    beat_frames = np.arange(phase, len(flux), period)
    # Har bir bitni yaqin cho'qqiga ozgina tortish
    refined = []
    for b in beat_frames:
        a, c = max(0, b - 3), min(len(flux), b + 4)
        refined.append(a + int(np.argmax(flux[a:c])))
    beats = [round(f / fps, 3) for f in refined]

    # Energiya egri chizig'i (har 0.5s) va "drop" — energiya eng ko'p oshgan joy
    rms_hop = int(SR * 0.5)
    m = len(y) // rms_hop
    energy = np.sqrt((y[: m * rms_hop].reshape(m, rms_hop) ** 2).mean(axis=1)) if m else np.zeros(0)
    drop = 0.0
    if m > 16:
        sm = np.convolve(energy, np.ones(4) / 4, mode="same")
        jump = sm[8:] - sm[:-8]
        k = int(np.argmax(jump[: int(m * 0.7)])) + 8
        drop = k * 0.5
        if beats:
            drop = min(beats, key=lambda b: abs(b - drop))
    return {
        "path": str(path), "duration": round(dur, 2), "bpm": round(bpm, 2), "beats": beats,
        "drop": round(float(drop), 3), "energy": [round(float(e), 4) for e in energy],
    }


def library(music_dir: Path) -> list[dict]:
    cache = music_dir / ".musiqa_tahlil.json"
    db = read_json(cache, {}) or {}
    tracks = []
    changed = False
    for p in list_media(music_dir, AUDIO_EXT):
        key = str(p.relative_to(music_dir))
        mt = p.stat().st_mtime
        if key not in db or db[key].get("mtime") != mt:
            log(f"Musiqa tahlili: {p.name}")
            info = analyze_track(p)
            info["mtime"] = mt
            db[key] = info
            changed = True
        t = dict(db[key])
        t["path"] = str(p)
        t["mood"] = p.parent.name.lower() if p.parent != music_dir else "any"
        tracks.append(t)
    if changed:
        write_json(cache, db)
    return tracks


def choose(tracks: list[dict], moods: list[str], need: float, rnd: random.Random,
           avoid: set[str] | None = None) -> dict | None:
    avoid = avoid or set()
    ok = [t for t in tracks if t["duration"] >= need * 0.8 and len(t["beats"]) > 8]
    if not ok:
        return None
    for mood in moods:
        pool = [t for t in ok if t["mood"] == mood and t["path"] not in avoid]
        if pool:
            return rnd.choice(pool)
    pool = [t for t in ok if t["path"] not in avoid] or ok
    return rnd.choice(pool)
