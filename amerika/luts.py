"""Uslub parametrlaridan .cube 3D LUT yaratish (rang korreksiyasi).

Bu LUT'larni DaVinci Resolve, CapCut (PC), Premiere'da ham ishlatish mumkin.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .styles import STYLES

LUMA = np.array([0.2126, 0.7152, 0.0722])


def _rgb_to_cbcr(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    y = rgb @ LUMA
    cb = (rgb[..., 2] - y) / 1.8556
    cr = (rgb[..., 0] - y) / 1.5748
    return cb, cr


def _ycbcr_to_rgb(y, cb, cr) -> np.ndarray:
    r = y + 1.5748 * cr
    b = y + 1.8556 * cb
    g = (y - LUMA[0] * r - LUMA[2] * b) / LUMA[1]
    return np.stack([r, g, b], axis=-1)


def grade(rgb: np.ndarray, p: dict) -> np.ndarray:
    """rgb: (...,3) 0..1 Rec.709 displey qiymatlari. Kinematografik grade qaytaradi."""
    x = rgb.astype(np.float64)

    # 1) Ekspozitsiya va oq balans (harorat: + issiq, tint: + qizg'ish/pushti)
    x = x * (2.0 ** p.get("exposure", 0.0))
    t, tn = p.get("temp", 0.0), p.get("tint", 0.0)
    x = x * np.array([1 + 0.06 * t, 1 - 0.02 * abs(t) - 0.03 * tn, 1 - 0.07 * t])

    # 2) Filmik S-kontrast (pivot atrofida), qora/oq chegaralari yumshoq
    c, piv = p.get("contrast", 0.3), p.get("pivot", 0.43)
    lin = np.clip(x, 0, None)  # displey fazosida ishlaymiz
    k = 2.0 + 9.0 * c
    s = 1.0 / (1.0 + np.exp(-k * (lin - piv)))
    s0 = 1.0 / (1.0 + np.exp(k * piv))
    s1 = 1.0 / (1.0 + np.exp(-k * (1 - piv)))
    s = (s - s0) / (s1 - s0)
    w = min(1.0, 0.35 + c)
    x = (1 - w) * lin + w * s

    # 3) Split-toning: soyalar va yorug' joylarga rang
    y = np.clip(x @ LUMA, 0, 1)[..., None]
    sh = np.array(p.get("shadow_tint", (0, 0, 0)))
    hi = np.array(p.get("highlight_tint", (0, 0, 0)))
    x = x + sh * (1 - y) ** 2 * 1.6 + hi * y ** 2 * 1.2

    # 4) Teal & orange: ranglarni ikki asosiy tonga tortish (Gollivud usuli)
    to = p.get("teal_orange", 0.0)
    y1 = x @ LUMA
    cb, cr = _rgb_to_cbcr(x)
    if to > 0:
        ocb, ocr = _rgb_to_cbcr(np.array([1.0, 0.58, 0.30]))
        tcb, tcr = _rgb_to_cbcr(np.array([0.10, 0.50, 0.58]))
        ang = np.arctan2(cr, cb)
        a_or, a_te = np.arctan2(ocr, ocb), np.arctan2(tcr, tcb)

        def adiff(a, b):
            return (a - b + np.pi) % (2 * np.pi) - np.pi

        d_or, d_te = adiff(ang, a_or), adiff(ang, a_te)
        to_or = np.abs(d_or) < np.abs(d_te)
        d = np.where(to_or, d_or, d_te)
        w = to * np.exp(-(d ** 2) / (2 * 0.9 ** 2))
        new_ang = ang - d * w
        mag = np.hypot(cb, cr)
        cb, cr = mag * np.cos(new_ang), mag * np.sin(new_ang)

    # 5) To'yinganlik + vibrance (kam to'yingan ranglarni ko'proq kuchaytiradi)
    sat, vib = p.get("saturation", 1.0), p.get("vibrance", 0.0)
    mag = np.hypot(cb, cr)
    boost = sat * (1 + vib * np.clip(1 - mag / 0.25, 0, 1))
    cb, cr = cb * boost, cr * boost
    x = _ycbcr_to_rgb(y1, cb, cr)

    # 6) Yorug' joylarni yumshoq "roll-off" (raqamli kesilish o'rniga plyonka kabi)
    knee = p.get("highlight_roll", 0.85)
    over = np.clip(x - knee, 0, None)
    x = np.where(x > knee, knee + (1 - knee) * (1 - np.exp(-over / max(1e-6, 1 - knee))), x)

    # 7) Qora darajasini ko'tarish (matte/plyonka qora)
    bl = p.get("black_lift", 0.0)
    x = bl + (1 - bl) * x
    return np.clip(x, 0, 1)


def write_cube(path: Path, params: dict, size: int = 33, title: str = "amerika") -> Path:
    r = np.linspace(0, 1, size)
    # .cube tartibi: R eng tez o'zgaradi
    b, g, rr = np.meshgrid(r, r, r, indexing="ij")
    rgb = np.stack([rr, g, b], axis=-1).reshape(-1, 3)
    out = grade(rgb, params)
    lines = [f'TITLE "{title}"', f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    lines += [f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}" for v in out]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def ensure_luts(lut_dir: Path, force: bool = False) -> dict[str, Path]:
    out = {}
    for name, st in STYLES.items():
        p = lut_dir / f"{name}.cube"
        if force or not p.exists():
            write_cube(p, st["grade"], title=st["nomi"])
        out[name] = p
    return out
