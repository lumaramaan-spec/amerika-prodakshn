"""Uslublar (variantlar). Har biri: rang (grade), plyonka effekti, montaj tempi, ovoz.

Yangi uslub qo'shish uchun STYLES ga yangi yozuv qo'shing — LUT avtomatik yaratiladi.
"""
from __future__ import annotations

STYLES: dict[str, dict] = {
    # Texas oltin soati: issiq quyosh, choy-ko'k soyalar, yumshoq plyonka. Kinematografik, sekinroq.
    "texas_golden": {
        "nomi": "Texas Golden Hour",
        "tavsif": "Issiq oltin nur, ko'kish soyalar, plyonka donasi, keng kino kadri",
        "grade": {
            "exposure": -0.02, "temp": 0.55, "tint": 0.05, "contrast": 0.32, "pivot": 0.50,
            "shadow_tint": (-0.020, 0.005, 0.030), "highlight_tint": (0.045, 0.020, -0.035),
            "saturation": 1.02, "vibrance": 0.10, "teal_orange": 0.40,
            "black_lift": 0.025, "highlight_roll": 0.85,
        },
        "grain": 7, "vignette": 0.55, "glow": 0.18, "sharpen": 0.25,
        "letterbox_16x9": True,
        "beats_per_shot": [4, 4, 8, 4, 2, 4],
        "slowmo_hero": True,
        "sfx_density": 0.30, "flash_cuts": False,
        "music_moods": ["cinematic", "country", "calm"],
        "nat_gain_db": -14, "music_gain_db": -3,
        "caption": {"primary": "&H00FFFFFF", "accent": "&H0045B4FF", "font": "Montserrat ExtraBold"},
    },
    # Amerika ustaxonasi: qattiq kontrast, po'lat-ko'k soyalar, amber yorug'lik. Tez, beatga urib kesish.
    "workshop_grit": {
        "nomi": "American Workshop Grit",
        "tavsif": "Qattiq kontrast, metall-ko'k soyalar, amber uchqunlar, tez kesimlar va zarbalar",
        "grade": {
            "exposure": -0.18, "temp": 0.15, "tint": 0.0, "contrast": 0.55, "pivot": 0.50,
            "shadow_tint": (-0.030, 0.000, 0.035), "highlight_tint": (0.040, 0.018, -0.030),
            "saturation": 0.82, "vibrance": 0.05, "teal_orange": 0.35,
            "black_lift": 0.012, "highlight_roll": 0.90,
        },
        "grain": 11, "vignette": 0.75, "glow": 0.08, "sharpen": 0.55,
        "letterbox_16x9": False,
        "beats_per_shot": [2, 2, 1, 2, 4, 2, 1, 1, 2],
        "slowmo_hero": False,
        "sfx_density": 0.55, "flash_cuts": True,
        "music_moods": ["energetic", "country", "cinematic"],
        "nat_gain_db": -10, "music_gain_db": -3,
        "caption": {"primary": "&H00FFFFFF", "accent": "&H0000C8FF", "font": "Anton", "size": 1.2},
    },
    # Gollivud blokbaster: klassik teal & orange, toza va boy.
    "hollywood_blockbuster": {
        "nomi": "Hollywood Teal & Orange",
        "tavsif": "Klassik blokbaster: teri ranglari issiq, fon choy-ko'k, boy kontrast",
        "grade": {
            "exposure": -0.08, "temp": 0.20, "tint": 0.0, "contrast": 0.42, "pivot": 0.50,
            "shadow_tint": (-0.035, 0.010, 0.045), "highlight_tint": (0.035, 0.012, -0.030),
            "saturation": 1.05, "vibrance": 0.12, "teal_orange": 0.75,
            "black_lift": 0.010, "highlight_roll": 0.88,
        },
        "grain": 5, "vignette": 0.50, "glow": 0.12, "sharpen": 0.35,
        "letterbox_16x9": True,
        "beats_per_shot": [4, 2, 2, 4, 4, 2],
        "slowmo_hero": True,
        "sfx_density": 0.40, "flash_cuts": False,
        "music_moods": ["cinematic", "energetic"],
        "nat_gain_db": -12, "music_gain_db": -3,
        "caption": {"primary": "&H00FFFFFF", "accent": "&H00FFD24A", "font": "Montserrat ExtraBold"},
    },
    # Netflix hujjatli: tabiiy, yumshoq, intervyular uchun.
    "netflix_doc": {
        "nomi": "Netflix Documentary",
        "tavsif": "Tabiiy, yumshoq kontrast, toza teri ranglari — intervyu va hikoyalar uchun",
        "grade": {
            "exposure": 0.0, "temp": 0.10, "tint": 0.0, "contrast": 0.18, "pivot": 0.50,
            "shadow_tint": (-0.010, 0.000, 0.015), "highlight_tint": (0.015, 0.008, -0.010),
            "saturation": 0.92, "vibrance": 0.08, "teal_orange": 0.15,
            "black_lift": 0.030, "highlight_roll": 0.80,
        },
        "grain": 4, "vignette": 0.35, "glow": 0.05, "sharpen": 0.20,
        "letterbox_16x9": False,
        "beats_per_shot": [4, 8, 4, 8],
        "slowmo_hero": False,
        "sfx_density": 0.12, "flash_cuts": False,
        "music_moods": ["calm", "cinematic"],
        "nat_gain_db": -12, "music_gain_db": -6,
        "caption": {"primary": "&H00FFFFFF", "accent": "&H00FFFFFF", "font": "Montserrat SemiBold"},
    },
    # Vintage Kodak plyonka: so'nik qora, issiq, nostalgik Amerika.
    "vintage_kodak": {
        "nomi": "Vintage Kodak Film",
        "tavsif": "70-80-yillar Amerika plyonkasi: so'nik qora, issiq sariq, kuchli dona",
        "grade": {
            "exposure": -0.04, "temp": 0.40, "tint": -0.05, "contrast": 0.22, "pivot": 0.50,
            "shadow_tint": (0.010, 0.020, 0.035), "highlight_tint": (0.050, 0.030, -0.040),
            "saturation": 0.85, "vibrance": 0.0, "teal_orange": 0.25,
            "black_lift": 0.070, "highlight_roll": 0.78,
        },
        "grain": 14, "vignette": 0.65, "glow": 0.22, "sharpen": 0.0,
        "letterbox_16x9": False,
        "beats_per_shot": [4, 4, 2, 4, 8],
        "slowmo_hero": True,
        "sfx_density": 0.20, "flash_cuts": False,
        "music_moods": ["country", "calm", "cinematic"],
        "nat_gain_db": -14, "music_gain_db": -4,
        "caption": {"primary": "&H00D8F0FF", "accent": "&H0060C8FF", "font": "Courier New"},
    },
}

DEFAULT_SET = ["workshop_grit", "texas_golden", "hollywood_blockbuster"]

FORMATS = {
    "9:16": (1080, 1920),   # Reels / TikTok / Shorts
    "4:5": (1080, 1350),    # Instagram lenta
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),   # YouTube
}


def resolve_styles(spec: str | None) -> list[str]:
    if not spec:
        return list(DEFAULT_SET)
    if spec.strip().lower() in ("all", "hammasi"):
        return list(STYLES)
    names = [s.strip() for s in spec.split(",") if s.strip()]
    bad = [n for n in names if n not in STYLES]
    if bad:
        raise SystemExit(f"Noma'lum uslub: {', '.join(bad)}. Mavjud: {', '.join(STYLES)}")
    return names
