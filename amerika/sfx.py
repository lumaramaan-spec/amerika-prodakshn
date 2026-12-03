"""Ovoz effektlarini (SFX) dasturiy sintez qilish: whoosh, impact, riser, hit, click.

SFX papkasiga o'zingizning fayllaringizni (masalan whoosh_2.wav) qo'ysangiz, ular ham
tasodifiy tanlanadi. Nom prefiksi turini bildiradi: whoosh*, impact*, riser*, hit*, click*.
"""
from __future__ import annotations

import random
import wave
from pathlib import Path

import numpy as np

SR = 48000
KINDS = ("whoosh", "impact", "riser", "hit", "click")


def _write(path: Path, x: np.ndarray) -> None:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    peak = np.max(np.abs(x)) or 1.0
    x = x / peak * 0.89
    data = (x * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def _lp(x: np.ndarray, alpha: np.ndarray | float) -> np.ndarray:
    """Vaqt bo'yicha o'zgaruvchan bir qutbli past chastota filtri."""
    y = np.empty_like(x)
    a = np.broadcast_to(np.asarray(alpha, dtype=np.float64), x.shape)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def _noise(n, rng):
    return rng.standard_normal(n)


def whoosh(rng, dur=0.7) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t ** 0.8) ** 2
    sweep = 0.02 + 0.35 * np.sin(np.pi * t) ** 1.5
    lo = _lp(_noise(n, rng), sweep)
    hi = lo - _lp(lo, 0.01)
    x = hi * env
    pan = np.clip(t * 1.4 - 0.2, 0, 1)
    return np.stack([x * (1 - 0.6 * pan), x * (0.4 + 0.6 * pan)], axis=1)


def impact(rng, dur=1.6) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 38 + 90 * np.exp(-t * 9)
    phase = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(phase) * np.exp(-t * 2.6)
    crack = _lp(_noise(n, rng), 0.25) * np.exp(-t * 28)
    tail = _lp(_noise(n, rng), 0.03) * np.exp(-t * 3.5) * 0.4
    x = np.tanh(1.8 * (boom + 0.5 * crack + tail))
    return x


def riser(rng, dur=2.5) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    nz = _lp(_noise(n, rng), 0.01 + 0.5 * t ** 2)
    nz = nz - _lp(nz, 0.005)
    f = 180 * 2 ** (t * 3)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    env = t ** 2.2
    env[-int(SR * 0.03):] *= np.linspace(1, 0, int(SR * 0.03))
    return (nz + tone) * env


def hit(rng, dur=0.5) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 12)
    snap = _lp(_noise(n, rng), 0.6) * np.exp(-t * 60)
    return np.tanh(2.0 * (body + 0.6 * snap))


def click(rng, dur=0.12) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = _noise(n, rng) * np.exp(-t * 300)
    x[int(SR * 0.04):] += _noise(n - int(SR * 0.04), rng) * np.exp(-t[: n - int(SR * 0.04)] * 220) * 0.7
    return x - _lp(x, 0.1)


GEN = {"whoosh": whoosh, "impact": impact, "riser": riser, "hit": hit, "click": click}


def ensure_sfx(sfx_dir: Path, force: bool = False) -> None:
    sfx_dir.mkdir(parents=True, exist_ok=True)
    for kind, fn in GEN.items():
        for i in range(1, 4):
            p = sfx_dir / f"{kind}_gen{i}.wav"
            if force or not p.exists():
                _write(p, fn(np.random.default_rng(1000 * i + len(kind))))


def pick(sfx_dir: Path, kind: str, rnd: random.Random) -> Path | None:
    files = sorted(p for p in sfx_dir.glob(f"{kind}*") if p.suffix.lower() in (".wav", ".mp3", ".flac", ".ogg", ".m4a"))
    user = [p for p in files if "_gen" not in p.stem]
    pool = user or files
    return rnd.choice(pool) if pool else None


SFX_DUR = {"whoosh": 0.7, "impact": 1.6, "riser": 2.5, "hit": 0.5, "click": 0.12}
# Effekt "zarba nuqtasi" fayl boshidan qancha keyin keladi (kesimga moslash uchun)
SFX_SYNC = {"whoosh": 0.38, "impact": 0.0, "riser": 2.5, "hit": 0.0, "click": 0.0}
