"""EDL ni tayyor videoga aylantirish: kesish, kadrlash, rang, plyonka, subtitr, musiqa, SFX, ovoz miksi."""
from __future__ import annotations

import random
import shutil
from pathlib import Path

from .analyze import hdr_filter
from .captions import build_ass, map_words
from .edl import sfx_offsets
from .probe import probe
from .sfx import pick
from .styles import FORMATS, STYLES
from .util import ROOT, ffmpeg, log, warn

AR = 48000


def _frames(t: float, fps: int) -> int:
    return int(round(t * fps))


def _venc(enc: str, final: bool) -> list[str]:
    if enc == "nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "18" if final else "14",
                "-b:v", "0", "-profile:v", "high", "-pix_fmt", "yuv420p"]
    if final:
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p"]


def _atempo(speed: float) -> str:
    if abs(speed - 1.0) < 1e-3:
        return ""
    chain, s = [], speed
    while s < 0.5:
        chain.append("atempo=0.5")
        s /= 0.5
    chain.append(f"atempo={s:.4f}")
    return ",".join(chain) + ","


def render_segments(edl: dict, work: Path, caps: dict, enc: str) -> tuple[Path, Path]:
    W, H = FORMATS[edl["format"]]
    fps = edl["fps"]
    infos: dict[str, dict] = {}
    vlist, alist = [], []
    for i, s in enumerate(edl["segments"]):
        vsrc = s["video"]
        if vsrc not in infos:
            infos[vsrc] = probe(Path(vsrc))
        info = infos[vsrc]
        n = _frames(s["start"] + s["dur"], fps) - _frames(s["start"], fps)
        if n <= 0:
            continue
        speed = s.get("speed", 1.0)
        in_len = s["dur"] * speed + 0.5
        cx = min(1.0, max(0.0, s.get("crop_x", 0.5)))
        zoom = s.get("zoom", 1.0)
        pre = hdr_filter(info, caps.get("zscale", False))
        g = s.get("gamma", 1.0)
        eq = f"eq=gamma={g}," if abs(g - 1.0) > 0.02 else ""
        vf = (f"{pre}{eq}setpts=(PTS-STARTPTS)/{speed},fps={fps},tpad=stop_mode=clone:stop_duration=3,"
              f"scale={int(W * zoom)}:{int(H * zoom)}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*0.5,setsar=1,format=yuv420p")
        vo = work / f"v_{i:03d}.mp4"
        ffmpeg(["-ss", f"{s['in']:.3f}", "-t", f"{in_len:.3f}", "-i", vsrc, "-vf", vf,
                "-frames:v", str(n), "-an", *_venc(enc, False), "-r", str(fps), str(vo)])
        vlist.append(vo)

        # Ovoz bo'lagi (aniq namuna soni = kadr soni * 1600)
        asrc = s.get("audio", vsrc)
        if asrc not in infos:
            infos[asrc] = probe(Path(asrc))
        a_in = s.get("audio_in", s["in"])
        a_speed = speed if "audio" not in s else 1.0
        samples = n * AR // fps
        ao = work / f"a_{i:03d}.wav"
        dur_out = n / fps
        if infos[asrc]["has_audio"]:
            af = (f"{_atempo(a_speed)}aresample={AR},apad,atrim=end_sample={samples},"
                  f"afade=t=in:d=0.008,afade=t=out:st={max(0, dur_out - 0.015):.3f}:d=0.015")
            ffmpeg(["-ss", f"{a_in:.3f}", "-t", f"{s['dur'] * a_speed + 0.5:.3f}", "-i", asrc,
                    "-vn", "-af", af, "-ac", "2", "-ar", str(AR), "-c:a", "pcm_s16le", str(ao)])
        else:
            ffmpeg(["-f", "lavfi", "-i", f"anullsrc=r={AR}:cl=stereo", "-af", f"atrim=end_sample={samples}",
                    "-c:a", "pcm_s16le", str(ao)])
        alist.append(ao)

    (work / "v.txt").write_text("".join(f"file '{p.name}'\n" for p in vlist), encoding="utf-8")
    (work / "a.txt").write_text("".join(f"file '{p.name}'\n" for p in alist), encoding="utf-8")
    ffmpeg(["-f", "concat", "-safe", "0", "-i", "v.txt", "-c", "copy", "body.mp4"], cwd=work)
    ffmpeg(["-f", "concat", "-safe", "0", "-i", "a.txt", "-c", "copy", "nat.wav"], cwd=work)
    return work / "body.mp4", work / "nat.wav"


def video_chain(edl: dict, st: dict, size: tuple[int, int], dur: float, has_ass: bool) -> str:
    W, H = size
    f = ["[0:v]format=gbrp,lut3d=file=grade.cube:interp=tetrahedral"]
    chain = ",".join(f)
    if st.get("glow", 0) > 0:
        # Halation/glow: yorug' joylardan yumshoq nur (past o'lchamda hisoblanadi — tez)
        chain += (f",split[g0][g1];[g1]scale={W // 4}:{H // 4},colorlevels=rimin=0.62:gimin=0.62:bimin=0.62,"
                  f"gblur=sigma={max(2, H // 180)},scale={W}:{H}:flags=bilinear,format=gbrp[g2];"
                  f"[g0][g2]blend=all_mode=screen:all_opacity={st['glow']:.2f}")
    chain += ",format=yuv420p"
    if st.get("sharpen", 0) > 0:
        chain += f",unsharp=5:5:{st['sharpen']:.2f}:5:5:0"
    if st.get("grain", 0) > 0:
        chain += f",noise=c0s={st['grain']}:c0f=t+u"
    if st.get("vignette", 0) > 0:
        chain += f",vignette=angle={0.15 + 0.5 * st['vignette']:.3f}"
    if edl["format"] == "16:9" and st.get("letterbox_16x9"):
        bar = int((H - W / 2.39) / 2)
        chain += (f",drawbox=x=0:y=0:w=iw:h={bar}:c=black:t=fill"
                  f",drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:c=black:t=fill")
    for s in edl["segments"]:
        if s.get("flash"):
            a = s["start"]
            chain += f",drawbox=x=0:y=0:w=iw:h=ih:c=white@0.55:t=fill:enable='between(t,{a:.3f},{a + 0.07:.3f})'"
    if has_ass:
        chain += ",ass=subs.ass:fontsdir=fonts"
    chain += f",fade=t=out:st={max(0, dur - 0.45):.3f}:d=0.45[vout]"
    return chain


def render(edl: dict, out_path: Path, work: Path, caps: dict, sfx_dir: Path, lut: Path,
           transcripts: dict[str, list] | None = None, enc: str = "x264") -> Path:
    st = STYLES[edl["style"]]
    size = FORMATS[edl["format"]]
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    log(f"Render: {out_path.name} ({len(edl['segments'])} kadr)")
    body, nat = render_segments(edl, work, caps, enc)
    nframes = sum(_frames(s["start"] + s["dur"], edl["fps"]) - _frames(s["start"], edl["fps"])
                  for s in edl["segments"])
    dur = nframes / edl["fps"]
    shutil.copy(lut, work / "grade.cube")

    has_ass = False
    if caps.get("ass"):
        words = map_words(edl, transcripts or {}) if edl.get("captions", {}).get("enabled") else []
        if words or edl.get("titles"):
            build_ass(edl, size, st["caption"], words, work / "subs.ass",
                      uppercase=edl["style"] == "workshop_grit")
            has_ass = True
            fonts = ROOT / "fonts"
            if fonts.is_dir():
                shutil.copytree(fonts, work / "fonts")
            else:
                (work / "fonts").mkdir()
    elif edl.get("titles") or edl.get("captions", {}).get("enabled"):
        warn("FFmpeg'da libass yo'q — sarlavha/subtitr qo'shilmadi.")

    inputs = ["-i", body.name, "-i", nat.name]
    afil = []
    idx = 2
    voice = edl.get("voice")
    if voice:
        afil.append("[1:a]highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,"
                    f"volume={edl.get('nat_gain_db', 0)}dB,asplit=2[nat][sc]")
    else:
        afil.append(f"[1:a]volume={edl.get('nat_gain_db', -12)}dB[nat]")
    mix = ["[nat]"]
    m = edl.get("music")
    if m and Path(m["path"]).exists():
        inputs += ["-ss", f"{m['start']:.3f}", "-t", f"{dur + 1:.3f}", "-i", m["path"]]
        fade_in = 0.8 if voice else 0.03
        chain = (f"[{idx}:a]aresample={AR},afade=t=in:d={fade_in},afade=t=out:st={max(0, dur - 1.8):.3f}:d=1.8,"
                 f"volume={m.get('gain_db', -3)}dB")
        if voice:
            afil.append(chain + "[mraw]")
            afil.append("[mraw][sc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=450[mus]")
        else:
            afil.append(chain + "[mus]")
        mix.append("[mus]")
        idx += 1
    elif voice:
        afil.append("[sc]anullsink")
    rnd = random.Random(len(edl["segments"]) * 7 + int(dur * 10))
    for kind, at, gain in sfx_offsets(edl):
        f = pick(sfx_dir, kind, rnd)
        if not f:
            continue
        inputs += ["-i", str(f)]
        ms = int(at * 1000)
        afil.append(f"[{idx}:a]aresample={AR},adelay={ms}|{ms},volume={gain}dB[s{idx}]")
        mix.append(f"[s{idx}]")
        idx += 1
    afil.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,"
                f"loudnorm=I=-14:TP=-1.0:LRA=11,aresample={AR},atrim=0:{dur:.3f}[aout]")

    fc = video_chain(edl, st, size, dur, has_ass) + ";" + ";".join(afil)
    tmp_out = work / "final.mp4"
    ffmpeg([*inputs, "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            *_venc(enc, True), "-r", str(edl["fps"]), "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", tmp_out.name], cwd=work)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(tmp_out), out_path)
    # Muqova (poster) — hook kadridan
    try:
        ffmpeg(["-ss", "0.6", "-i", str(out_path), "-frames:v", "1", "-q:v", "3",
                str(out_path.with_suffix(".jpg"))])
    except RuntimeError:
        pass
    shutil.rmtree(work, ignore_errors=True)
    return out_path
