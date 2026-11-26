#!/usr/bin/env python3
"""unslop-video helper. Python stdlib only; needs ffmpeg and ffprobe on PATH.

    python3 unslop.py probe <clip>          writes unslop/<clip>/probe.json + PNGs
    python3 unslop.py render <edit.json>    renders the edit next to it, writes <edit>.sh, re-probes
    python3 unslop.py scrub <clip> <t>...   one row of 12 stamped frames, 0.1 s apart, centred on each t
"""
import bisect
import json
import math
import re
import shlex
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

# Thresholds: guesses until calibrated against corpus/labels.json (calibrate.py).
# Keys in "flags" are tell numbers from references/tells.md.
FLICKER = 1.0        # median luma jitter within shots, 8-bit levels       (tell 6)
SAT_HIGH = 45.0      # mean SATAVG                                          (tell 10)
SHOT_SPREAD = 20.0   # max-min of per-shot mean luma or saturation          (tell 12)
GEN_LENGTHS = (5, 6, 8, 10, 15, 20)  # common generator clip lengths, s    (tell 15)
GEN_TOL = 0.15       # s
FREEZE_HEAD = 0.1    # a freeze starting before this is a frozen opening   (tell 5)
LUFS, LUFS_TOL = -14.0, 1.0  # loudness target                             (tell 18)
SILENT = -50.0       # integrated LUFS below this counts as a silent track  (tell 19)
PAUSE_SD = 3.0       # dB: voice-band RMS steadier than this over 0.4 s = no speech (music bed allowed)
PAUSE_MIN = 0.3      # s: shortest pause worth cutting in
SPIKE_RATIO = 3.0    # frame YDIF / shot median YDIF = morph candidate for a strip
SCENE = 10           # scdet threshold, 0-100

# Looks for AI footage. Real product footage ("show" segments) is never graded, and "none" leaves a
# source alone that is itself real: screen recordings, or the project's own rendered motion graphics.
LOOKS = {
    "none": {"grade": "", "grain": 0},
    "clean": {"grade": "eq=saturation=0.92", "grain": 0},
    "doc": {"grade": "eq=saturation=0.88:contrast=0.97,curves=all='0/0.02 0.5/0.5 1/0.96'", "grain": 5},
    "film": {"grade": "eq=saturation=0.8:contrast=0.95,curves=all='0/0.04 0.25/0.22 0.75/0.78 1/0.94',"
                      "colorbalance=rh=0.02:bh=-0.03", "grain": 9},
}
HEX = re.compile(r"#[0-9a-fA-F]{6}")
AFMT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg"}


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stderr[-1500:]}")
    return p


def stream_info(path):
    info = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                           "-of", "json", str(path)]).stdout)
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    if v is None:
        raise RuntimeError(f"{path}: no video stream")
    fps = 0.0
    for key in ("avg_frame_rate", "r_frame_rate"):
        num, _, den = v.get(key, "0/0").partition("/")
        if float(den or 0) and float(num):
            fps = float(num) / float(den)
            break
    fmt = info.get("format", {})
    return {
        "duration": float(fmt.get("duration") or v.get("duration") or 0),
        "fps": round(fps, 3),
        "size": [v["width"], v["height"]],
        "audio": any(s.get("codec_type") == "audio" for s in streams),
        "hdr": v.get("color_transfer") in ("smpte2084", "arib-std-b67"),
        "tags": fmt.get("tags", {}),
    }


def finite(x):
    x = float(x)
    return round(x, 2) if math.isfinite(x) else None


def mean(xs):
    return round(statistics.fmean(xs), 2) if xs else 0.0


def intervals(log, kind, duration):
    starts = [float(x) for x in re.findall(rf"{kind}_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(rf"{kind}_end: ([\d.]+)", log)]
    ends += [duration] * (len(starts) - len(ends))  # still running at EOF
    return [[round(max(s, 0), 2), round(e, 2)] for s, e in zip(starts, ends)]


# ---------------------------------------------------------------- probe

def pauses(path, hop=0.05, win=8):
    """Gaps in speech, safe to cut in. Promos run a music bed under the voice, so a level threshold
    finds nothing; speech swings 10-20 dB between syllables while a bed holds steady. A pause is
    where the 300-3400 Hz RMS stays within PAUSE_SD dB and below its median for 0.4 s, or drops below -50 dB."""
    # ponytail: steadiness heuristic; a drum-heavy bed hides pauses (safe: fewer cut points, not wrong ones)
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
               f"aresample=48000,highpass=f=300,lowpass=f=3400,asetnsamples=n={round(48000 * hop)},"
               "astats=metadata=1:reset=1,ametadata=mode=print:key=lavfi.astats.Overall.RMS_level",
               "-f", "null", "-"]).stderr
    rms = [max(float(x), -120.0) if x.lstrip("-").replace(".", "", 1).isdigit() else -120.0
           for x in re.findall(r"RMS_level=(\S+)", log)]
    calm, mid = [False] * len(rms), statistics.median(rms or [0])
    for i in range(len(rms) - win + 1):
        w = rms[i:i + win]  # a held vowel is steady too, but louder than the bed: require below-median level
        if max(w) < -50 or (statistics.pstdev(w) < PAUSE_SD and statistics.fmean(w) < mid):
            calm[i:i + win] = [True] * win
    out, start = [], None
    for i, c in enumerate(calm + [False]):
        if c and start is None:
            start = i
        elif not c and start is not None:
            if (i - start) * hop >= PAUSE_MIN:
                out.append([round(start * hop, 2), round(i * hop, 2)])
            start = None
    return out


def analyse(path, info):
    """One video decode pass (per-frame stats, scene cuts, freezes, loudness) plus an audio pass for pauses."""
    d = info["duration"]
    vf = f"scale=640:-2,freezedetect=n=0.003:d=0.5,signalstats,scdet=threshold={SCENE},metadata=mode=print"
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vf", vf]
    if info["audio"]:
        cmd += ["-af", f"loudnorm=I={LUFS}:TP=-1:print_format=json"]
    log = run(cmd + ["-f", "null", "-"]).stderr

    frames = []
    for line in log.splitlines():
        if "pts_time:" in line:
            frames.append({"t": float(line.split("pts_time:")[1].split()[0])})
        elif frames:
            m = re.search(r"lavfi\.(?:signalstats|scd)\.(\w+)=(\S+)", line)
            if m:
                frames[-1][m[1]] = float(m[2])
    if not frames:
        raise RuntimeError(f"{path}: no frames decoded")

    cuts = [f["t"] for f in frames if "time" in f]
    bounds = [0.0] + cuts + [d]
    shots = [[round(a, 3), round(b, 3)] for a, b in zip(bounds, bounds[1:])]
    by_shot = [[] for _ in shots]
    for f in frames:
        by_shot[bisect.bisect_right(cuts, f["t"])].append(f)
    inner = [fs[2:] for fs in by_shot]  # drop the cut frame and the one after

    # Deviation from the local linear trend: flicker scores high, fades and pans don't.
    # ponytail: global luma only; texture shimmer is left to Claude's eyes on the strips.
    jitter = sorted(abs(fs[i]["YAVG"] - (fs[i - 1]["YAVG"] + fs[i + 1]["YAVG"]) / 2)
                    for fs in inner for i in range(1, len(fs) - 1))
    jit_med = round(statistics.median(jitter), 2) if jitter else 0.0
    jit_p90 = round(jitter[int(0.9 * (len(jitter) - 1))], 2) if jitter else 0.0

    cands = []
    for fs in inner:
        if len(fs) >= 5:
            med = max(statistics.median(f.get("YDIF", 0) for f in fs), 0.5)
            cands += [(f.get("YDIF", 0) / med, f["t"]) for f in fs if f.get("YDIF", 0) / med >= SPIKE_RATIO]
    spikes = []
    for _, t in sorted(cands, reverse=True):
        if len(spikes) < 3 and all(abs(t - s) >= 1 for s in spikes):
            spikes.append(round(t, 3))

    sat_shot = [mean([f.get("SATAVG", 0) for f in fs]) for fs in by_shot if fs]
    luma_shot = [mean([f.get("YAVG", 0) for f in fs]) for fs in by_shot if fs]
    sat = mean([f.get("SATAVG", 0) for f in frames])
    freeze = intervals(log, "freeze", d)

    loud = None
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", log)
    if m:
        j = json.loads(m[0])
        loud = {"I": finite(j["input_i"]), "TP": finite(j["input_tp"]), "LRA": finite(j["input_lra"]),
                "thresh": finite(j["input_thresh"]), "offset": finite(j["target_offset"])}

    flags = {}
    if info["hdr"]:
        flags["hdr"] = "HDR source: tone-mapping is out of scope, stop and tell the user"
    if freeze and freeze[0][0] < FREEZE_HEAD:
        flags["5"] = f"frozen opening {freeze[0][0]}-{freeze[0][1]}s"
    if jit_med > FLICKER:
        flags["6"] = f"luma jitter {jit_med} > {FLICKER}"
    if sat > SAT_HIGH:
        flags["10"] = f"mean saturation {sat} > {SAT_HIGH}"
    if len(shots) > 1 and max(max(sat_shot) - min(sat_shot), max(luma_shot) - min(luma_shot)) > SHOT_SPREAD:
        flags["12"] = f"shots differ: luma {luma_shot}, saturation {sat_shot}"
    gen = [round(b - a, 2) for a, b in shots if any(abs(b - a - g) <= GEN_TOL for g in GEN_LENGTHS)]
    if gen and 2 * len(gen) >= len(shots):
        flags["15"] = f"{len(gen)}/{len(shots)} shots at generator lengths {gen}"
    if not info["audio"]:
        flags["19"] = "no audio stream"
    elif not loud or loud["I"] is None or loud["I"] < SILENT:
        flags["19"] = "audio track is silent"
    elif abs(loud["I"] - LUFS) > LUFS_TOL:
        flags["18"] = f"{loud['I']} LUFS, target {LUFS}"

    return {
        "shots": shots,
        "flicker": {"median": jit_med, "p90": jit_p90},
        "motion": mean([f.get("YDIF", 0) for fs in inner for f in fs]),
        "spikes": sorted(spikes),
        "saturation": {"mean": sat, "per_shot": sat_shot},
        "luma": {"mean": mean([f.get("YAVG", 0) for f in frames]),
                 "high": mean([f.get("YHIGH", 0) for f in frames]), "per_shot": luma_shot},
        "freeze": freeze,
        "pauses": pauses(path) if info["audio"] and "19" not in flags else [[0.0, round(d, 2)]],
        "loudness": loud,
        "flags": flags,
    }


def images(path, info, spikes, out, cuts=()):
    d, fps = info["duration"], info["fps"] or 24
    w, h = info["size"]
    small = "scale=480:-2" if w >= h else "scale=-2:480"

    def grab(name, vf, ss=0.0):
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ss:.3f}", "-i", str(path),
             "-vf", vf, "-frames:v", "1", str(out / name)])
        return name

    # Strips: 6 consecutive frames starting 2 before each spike, plus the last 6 (tell 5).
    strips = [grab(f"strip_{t:.2f}.png", f"{small},tile=3x2", max(0.0, t - 2 / fps)) for t in spikes]
    strips.append(grab("strip_tail.png", f"{small},tile=3x2", max(0.0, d - 6 / fps - 0.05)))
    # After a render: 3 frames either side of every cut, to catch half-dissolves and flash frames.
    strips += [grab(f"strip_cut_{t:.2f}.png", f"{small},tile=3x2", max(0.0, t - 3 / fps)) for t in cuts]
    # Sheet: one frame every ~2 s (12-32 frames), each stamped with its source time so cuts can be read off it.
    cols = 8 if h > w else 4
    n = min(32, -(-max(12, round(d / 2)) // cols) * cols)  # whole rows, so no tile is left blank
    # select, not fps: at this low rate fps keeps the last frame of each window, ~1 s after its stamp
    tile = (f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{d / n:.3f})',{small},%s,"
            f"tile={cols}x{-(-n // cols)}")
    stamp = "drawtext=text='%{pts\\:hms}':x=6:y=6:fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.7"
    try:
        sheet = grab("sheet.png", tile % stamp)
    except RuntimeError:  # ffmpeg without fontconfig: no stamps, times are k * duration / n
        sheet = grab("sheet.png", tile % "null")
    found = {
        "sheet": sheet,
        "crop": grab("crop.png", f"crop={min(w, 512)}:{min(h, 512)}", d / 2),
        "strips": strips,
    }
    if info["audio"]:  # Claude can't listen: speech is harmonic stacks, a bed is flat lines, a clipped word shows
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-lavfi",
             "highpass=f=150,showspectrumpic=s=2400x300:legend=1:stop=5000:scale=log", str(out / "spectrum.png")])
        found["spectrum"] = "spectrum.png"
        if cuts:  # 3 s around every join, one row each, join marked: a word sliced in half ends on the line
            ins, g = [], []
            for k, t in enumerate(cuts):
                ins += ["-ss", f"{max(0.0, t - 1.5):.3f}", "-t", "3", "-i", str(path)]
                g.append(f"[{k}:a]highpass=f=150,showspectrumpic=s=900x110:legend=0:stop=5000:scale=log,"
                         f"drawbox=x=iw*{min(t, 1.5) / 3:.3f}:y=0:w=2:h=ih:color=white,"
                         f"drawtext=text='{t:.2f}':x=4:y=4:fontsize=16:fontcolor=yellow[s{k}]")
            g.append("".join(f"[s{k}]" for k in range(len(cuts))) + (f"vstack=inputs={len(cuts)}" if len(cuts) > 1 else "null"))
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(g),
                 "-frames:v", "1", str(out / "spectrum_cuts.png")])
            found["spectrum_cuts"] = "spectrum_cuts.png"
    return found


def scrub(path, times, out_root=Path("unslop"), step=0.1):
    """Frame-accurate look at moments: where a dissolve starts and ends, the first clean frame of a scene."""
    need_ffmpeg()
    path, times = Path(path), [float(t) for t in times]
    if not path.is_file() or not times:
        raise RuntimeError(f"scrub needs a clip and at least one time, got {path} {times}")
    w, h = stream_info(path)["size"]
    small = "scale=-2:320" if h > w else "scale=320:-2"
    stamp = "drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.7"
    ins, g = [], []
    for k, t in enumerate(times):
        ins += ["-ss", f"{max(0.0, t - 6 * step):.3f}", "-t", f"{13 * step:.3f}", "-i", str(path)]
        g.append(f"[{k}:v]select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{step - 0.005})',"
                 f"{small},{stamp},tile=12x1,setpts=0[r{k}]")  # rows meet at pts 0 in vstack
    g.append("".join(f"[r{k}]" for k in range(len(times))) + (f"vstack=inputs={len(times)}" if len(times) > 1 else "null"))
    out = Path(out_root) / path.stem
    out.mkdir(parents=True, exist_ok=True)
    name = out / f"scrub_{'_'.join(f'{t:g}' for t in times[:4])}.png"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-copyts", *ins, "-filter_complex", ";".join(g),
         "-frames:v", "1", str(name)])
    return name


def need_ffmpeg():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"{tool} not found. Install ffmpeg: brew install ffmpeg | "
                               "sudo apt install ffmpeg | winget install ffmpeg")


def probe(path, out_root=Path("unslop"), cuts=()):
    need_ffmpeg()
    path = Path(path)
    if not path.is_file():
        raise RuntimeError(f"{path}: no such file")
    info = stream_info(path)
    if info["duration"] <= 0:
        raise RuntimeError(f"{path}: could not read duration")
    out = Path(out_root) / path.stem
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("strip_*.png"):  # a re-render must not leave the last render's joins behind
        old.unlink()
    result = {"file": str(path), **info, **analyse(path, info)}
    result["images"] = images(path, info, result["spikes"], out, cuts)
    (out / "probe.json").write_text(json.dumps(result, indent=2))
    return result


# ---------------------------------------------------------------- render

def even(x):
    return int(x) // 2 * 2


def fit(size, W, H, mode, x, y, bg):
    """Scale a source into the WxH frame: crop to fill or pad to fit; x, y = 0..1 position."""
    if mode == "pad":
        return (f"scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                f"pad={W}:{H}:(ow-iw)*{x}:(oh-ih)*{y}:color={bg}")
    sw, sh = size
    cw, ch = (even(sh * W / H), even(sh)) if sw * H > sh * W else (even(sw), even(sw * H / W))
    return f"crop={cw}:{ch}:{round((sw - cw) * x)}:{round((sh - ch) * y)},scale={W}:{H}"


def check_edit(e, info, total):
    bad = []
    W, H = e["target"]["size"]
    if info["hdr"]:
        bad.append("HDR source is not supported")
    if not (isinstance(W, int) and isinstance(H, int) and W > 0 and H > 0 and W % 2 == 0 and H % 2 == 0):
        bad.append("target.size must be two positive even integers")
    look = e.get("look", "clean")
    if (look if isinstance(look, str) else look.get("base", "clean")) not in LOOKS:
        bad.append(f"look base must be one of {sorted(LOOKS)}")
    style = e.get("style", {})
    font = style.get("font")
    if font and not Path(font).is_file():
        bad.append(f"style.font {font} not found")
    segs = e.get("segments") or []
    if not segs:
        bad.append("no segments")
    for i, s in enumerate(segs):
        colors = [style.get("fg"), style.get("bg")]
        if "card" in s:
            c = s["card"]
            colors += [c.get("fg"), c.get("bg")]
            if not 0 < c.get("dur", 0) <= 10:
                bad.append(f"segment {i}: card.dur must be 0-10s")
            if c.get("logo") and not Path(c["logo"]).is_file():
                bad.append(f"segment {i}: logo {c['logo']} not found")
            continue
        a, b = (s.get("src") or [None, None])[:2]
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and 0 <= a < b <= info["duration"] + 0.05):
            bad.append(f"segment {i}: src must be [start, end] within 0-{info['duration']:.2f}s")
        if not 0.5 <= s.get("speed", 1) <= 2:
            bad.append(f"segment {i}: speed must be 0.5-2")
        if s.get("fit", "crop") not in ("crop", "pad"):
            bad.append(f"segment {i}: fit must be crop or pad")
        if s.get("show") and not Path(s["show"]).is_file():
            bad.append(f"segment {i}: show {s['show']} not found")
        bad += [f"segment {i}: color {c} must be #rrggbb" for c in colors if c and not HEX.fullmatch(c)]
    for c in e.get("captions", []):
        t0, t1 = c.get("t", [None, None])
        if not (isinstance(t0, (int, float)) and isinstance(t1, (int, float)) and 0 <= t0 < t1 <= total + 0.05):
            bad.append(f"caption {c.get('text', '')[:20]!r}: t must be [start, end] within 0-{total:.2f}s")
    if bad:
        raise RuntimeError("edit.json: " + "; ".join(dict.fromkeys(bad)))


def render(edit_path):
    """Build one ffmpeg graph from edit.json (see references/recipes.md). Paths are relative to the cwd."""
    need_ffmpeg()
    edit_path = Path(edit_path).resolve()
    out = edit_path.parent
    e = json.loads(edit_path.read_text())
    src = Path(e["source"]).resolve()
    info = stream_info(src)
    e.setdefault("target", {}).setdefault("size", info["size"])
    W, H = e["target"]["size"]
    fps = e["target"].get("fps") or round(info["fps"]) or 30
    segs = e.get("segments") or []
    lens = [s["card"].get("dur", 0) if "card" in s else
            (s["src"][1] - s["src"][0]) / (1 if s.get("show") else s.get("speed", 1))
            for s in segs if "card" in s or len(s.get("src") or []) == 2]
    total = sum(lens)
    cuts = [round(sum(lens[:k]), 2) for k in range(1, len(lens))][:12]  # output times of the joins
    check_edit(e, info, total)

    style = {"fg": "#ffffff", "bg": "#000000", **e.get("style", {})}
    font = None
    if style.get("font"):  # staged next to the edit so filter args stay free of path escaping
        font = "font" + Path(style["font"]).suffix
        shutil.copyfile(style["font"], out / font)
    look = e.get("look", "clean")
    look = {"base": look} if isinstance(look, str) else look
    lk = {**LOOKS[look.get("base", "clean")], **look}
    vlook = ",".join(x for x in (
        "deflicker=mode=pm:size=5" if lk.get("deflicker") else "",
        "deband" if lk.get("deband") else "",
        f"unsharp=5:5:-{lk['soften']}" if lk.get("soften") else "",
        lk.get("grade", ""),
        f"noise=c0s={lk['grain']}:c0f=t+u" if lk.get("grain") else "",
    ) if x)
    norm = f"fps={fps},setsar=1,format=yuv420p"
    audio = info["audio"]
    inputs = [["-i", str(src)]]

    def add_input(path, dur):
        p = Path(path).resolve()
        still = p.suffix.lower() in IMAGES
        inputs.append((["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}"] if still else []) + ["-i", str(p)])
        return len(inputs) - 1, p

    def texts(text, tag, y_last, size, fg, box=None, when=None):
        """One drawtext per line (centred without text_align, which older ffmpeg lacks); text via textfile."""
        lines = [ln for ln in text.splitlines() if ln.strip()]
        pitch = round(size * 1.6)
        out_parts = []
        for j, line in enumerate(lines):
            name = f"txt_{tag}_{j}.txt"
            (out / name).write_text(line)
            opts = ([f"fontfile={font}"] if font else []) + [
                f"textfile={name}", "expansion=none", f"fontsize={size}", f"fontcolor={fg}",
                "x=(w-text_w)/2", f"y={round(y_last - (len(lines) - 1 - j) * pitch)}"]
            if box:
                opts += ["box=1", f"boxcolor={box}@0.85", f"boxborderw={size // 5}"]
            if when:
                opts.append(f"enable='between(t,{when[0]},{when[1]})'")
            out_parts.append("drawtext=" + ":".join(opts))
        return ",".join(out_parts)

    sv = [i for i, s in enumerate(segs) if "src" in s and not s.get("show")]
    sa = [i for i, s in enumerate(segs) if "src" in s] if audio else []
    g = []
    if sv:
        g.append(f"[0:v]split={len(sv)}" + "".join(f"[sv{i}]" for i in sv))
    if sa:
        g.append(f"[0:a]asplit={len(sa)}" + "".join(f"[sa{i}]" for i in sa))
    for i, s in enumerate(segs):
        if "card" in s:
            c, last = s["card"], f"cbg{i}"
            d, bg, fg = c["dur"], c.get("bg", style["bg"]), c.get("fg", style["fg"])
            g.append(f"color=c={bg}:s={W}x{H}:r={fps}:d={d}[{last}]")
            if c.get("logo"):
                k, _ = add_input(c["logo"], d)
                g.append(f"[{k}:v]scale={even(W * 0.5)}:{even(H * 0.25)}:force_original_aspect_ratio=decrease"
                         f":force_divisible_by=2[logo{i}]")
                g.append(f"[{last}][logo{i}]overlay=(main_w-overlay_w)/2:(main_h-overlay_h)/2-{H // 10}"
                         f":shortest=1[clogo{i}]")
                last = f"clogo{i}"
            t = texts(c.get("text", ""), f"card{i}", H * (0.62 if c.get("logo") else 0.5),
                      round(min(W, H) * 0.06), fg)
            g.append(f"[{last}]{t + ',' if t else ''}{norm}[v{i}]")
            if audio:
                g.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d},{AFMT}[a{i}]")
            continue
        a, b = s["src"]
        sp = 1 if s.get("show") else s.get("speed", 1)
        # on vertical targets a padded screenshot sits high, clear of the captions at 70%
        mode, x, y = s.get("fit"), s.get("x", 0.5), s.get("y", 0.35 if s.get("show") and H > W else 0.5)
        if s.get("show"):  # real footage over the source's time range; its audio keeps playing
            d = b - a
            k, p = add_input(s["show"], d)
            g.append(f"[{k}:v]{fit(stream_info(p)['size'], W, H, mode or 'pad', x, y, style['bg'])},"
                     f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={d:.3f},trim=duration={d:.3f},"
                     f"{norm}[v{i}]")
        else:
            chain = [f"trim={a}:{b}", f"setpts=(PTS-STARTPTS)/{sp}",
                     fit(info["size"], W, H, mode or "crop", x, y, style["bg"]), s.get("grade", ""), vlook, norm]
            g.append(f"[sv{i}]" + ",".join(c for c in chain if c) + f"[v{i}]")
        if audio:
            g.append(f"[sa{i}]atrim={a}:{b},asetpts=PTS-STARTPTS," + (f"atempo={sp}," if sp != 1 else "")
                     + f"{AFMT}[a{i}]")

    n = len(segs)
    g.append("".join(f"[v{i}]" + (f"[a{i}]" if audio else "") for i in range(n))
             + f"concat=n={n}:v=1:a={int(audio)}[vc]" + ("[ac]" if audio else ""))
    size = round(min(W, H) * 0.05)
    y_cap = H * (0.70 if H > W else 0.82)  # 9:16 keeps clear of the platform UI at the bottom
    caps = ",".join(t for t in (texts(c["text"], f"cap{j}", y_cap, size, style["fg"], style["bg"], c["t"])
                                for j, c in enumerate(e.get("captions", []))) if t)
    g.append(f"[vc]{caps or 'null'}[vout]")
    if audio:  # ponytail: single-pass loudnorm; re-probe checks it lands within LUFS_TOL
        g.append(f"[ac]loudnorm=I={LUFS}:TP=-1:LRA=11,aresample=48000,atrim=duration={total:.3f}[aout]")

    name = e.get("out", "final.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *[a for i in inputs for a in i],
           "-filter_complex", ";".join(g), "-map", "[vout]"]
    if audio:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-tune", "grain" if lk.get("grain") else "film",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "0",
            "-metadata", "comment=" + ("" if look.get("base") == "none" else "AI-generated; ") + "edited with unslop-video",
            name]  # a "none" look declares a real source: labelling it AI-generated would be false
    script = out / f"{edit_path.stem}.sh"
    script.write_text("#!/bin/sh\n# written by unslop.py render from " + edit_path.name + "; rerun to rebuild\n"
                      'cd "$(dirname "$0")" && ' + shlex.join(cmd) + "\n")
    run(cmd, cwd=out)

    before = out / "probe.json"
    after = probe(out / name, out, cuts)
    loud = after.get("loudness") or {}
    if "18" in after["flags"] and loud.get("I") is not None:
        # Sparse, peaky audio (sound effects, taps) sits on loudnorm's true-peak ceiling and lands 1-3 LU short.
        # Second pass: the measured gap as gain, and a limiter run at 4x rate so it catches true peaks
        # (at 48 kHz, clicks overshoot past it after AAC). Gain capped at 6 dB.
        gain = max(-6.0, min(6.0, LUFS - loud["I"]))
        fix = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", name, "-map", "0", "-c:v", "copy",
               "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.84:level=false:attack=2:release=50,"
                      "aresample=48000", "-c:a", "aac",
               "-b:a", "192k", "-map_metadata", "0", "-movflags", "+faststart", "level_" + name]
        run(fix, cwd=out)
        (out / ("level_" + name)).replace(out / name)
        with script.open("a") as f:
            f.write(shlex.join(fix) + " && mv " + shlex.quote("level_" + name) + " " + shlex.quote(name) + "\n")
        after = probe(out / name, out, cuts)
    return {
        "out": out / name,
        "planned": round(total, 2),
        "before": json.loads(before.read_text())["flags"] if before.is_file() else None,
        "after": after,
    }


def main(argv):
    if len(argv) < 2 or argv[0] not in ("probe", "render", "scrub") or (argv[0] != "scrub" and len(argv) != 2):
        sys.exit(__doc__)
    try:
        if argv[0] == "scrub":
            print(scrub(argv[1], argv[2:]))
            return
        if argv[0] == "probe":
            r = probe(argv[1])
            print(f"unslop/{Path(argv[1]).stem}/probe.json  ({r['duration']:.1f}s, {len(r['shots'])} shots, "
                  f"spikes at {r['spikes'] or 'none'})")
            flags = r["flags"]
        else:
            r = render(argv[1])
            a = r["after"]
            print(f"{r['out']}  {a['duration']:.2f}s (planned {r['planned']}s), {a['size'][0]}x{a['size'][1]}, "
                  f"loudness {(a['loudness'] or {}).get('I')} LUFS")
            if r["before"] is not None:
                print(f"  flags before: {', '.join(r['before']) or 'none'}  ->  after: {', '.join(a['flags']) or 'none'}")
            print(f"  look at: {r['out'].parent / r['out'].stem}/sheet.png and the strips next to it")
            flags = a["flags"]
    except RuntimeError as e:
        sys.exit(f"unslop: {e}")
    for tell, why in flags.items():
        print(f"  tell {tell}: {why}")


if __name__ == "__main__":
    main(sys.argv[1:])
