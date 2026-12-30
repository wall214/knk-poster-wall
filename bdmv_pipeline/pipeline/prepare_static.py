from pathlib import Path
import subprocess, glob, os, json, re
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(r"F:\空之境界_BDMV主机版")
ASSETS = ROOT / "assets_gen"
SUBS = ROOT / "subs"
for d in (ASSETS, SUBS):
    d.mkdir(parents=True, exist_ok=True)

FF = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffprobe.exe"
SHARED = Path(r"F:\BD海报墙_空之境界\_shared_media")
src_root = Path(glob.glob(r"F:\空之境界\*DBD-Raws*")[0])


def make_bgm_loop(src_mp3: Path, out_ac3: Path, sec: int = 60):
    if out_ac3.exists() and out_ac3.stat().st_size > 100_000:
        return
    cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src_mp3), "-t", str(sec),
           "-af", f"afade=t=in:st=0:d=0.5,afade=t=out:st={sec-1.5:.1f}:d=1.5",
           "-ac", "2", "-ar", "48000", "-c:a", "ac3", "-b:a", "192k", str(out_ac3)]
    subprocess.run(cmd, check=True)
    print("BGM loop:", out_ac3.name, round(out_ac3.stat().st_size / 1024**2, 2), "MB", flush=True)


def extract_jpn_pgs(mkv: Path, out_sup: Path):
    if out_sup.exists() and out_sup.stat().st_size > 10_000:
        return
    j = json.loads(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=index,codec_type:stream_tags=language", "-of", "json", str(mkv)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)
    subs = [s for s in j["streams"] if s["codec_type"] == "subtitle"]
    jpn = next((s for s in subs if s.get("tags", {}).get("language") == "jpn"), subs[0] if subs else None)
    if not jpn:
        print("no subs in", mkv.name, flush=True)
        return
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mkv), "-map", f"0:{jpn['index']}", "-c:s", "copy", str(out_sup)], check=True)
    print("PGS extracted:", out_sup.name, round(out_sup.stat().st_size / 1024**2, 1), "MB", flush=True)


def parse_ass_time(t: str) -> float:
    h, m, rest = t.strip().split(":")
    s, cs = rest.split(".")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(cs) / 100.0


def fmt_srt_time(sec: float) -> str:
    if sec < 0: sec = 0
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ass_to_srt(ass_path: Path, srt_out: Path, prefer_styles=True):
    txt = ass_path.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines()
    styles_count = {}
    raw_ev = []
    for l in lines:
        if not l.startswith("Dialogue:"):
            continue
        parts = l[len("Dialogue:"):].split(",", 9)
        if len(parts) < 10:
            continue
        st_s, en_s, style = parts[1], parts[2], parts[3].strip()
        styles_count[style] = styles_count.get(style, 0) + 1
        raw_ev.append((style, parse_ass_time(st_s), parse_ass_time(en_s), parts[9]))
    if prefer_styles and ("CNsub" in styles_count):
        chosen = [e for e in raw_ev if e[0] in ("CNsub", "EDC")]
    else:
        # fallback for bonus ASS without CNsub style: drop pure Japanese lyric styles JPsub/EDJ
        chosen = [e for e in raw_ev if e[0] not in ("JPsub", "EDJ")]
    clean = []
    for style, st, en, body in chosen:
        body = re.sub(r"\{[^}]*\}", "", body)
        body = body.replace("\\N", "\n").replace("\\n", "\n").replace("\\h", " ").strip()
        body = re.sub(r"[ \t]+", " ", body) if "\n" not in body else "\n".join(x.strip() for x in body.split("\n")).strip()
        if not body:
            continue
        clean.append((st, en, body))
    clean.sort(key=lambda e: (e[0], e[1]))
    # clamp overlaps so SRT cues do not overlap awkwardly
    fixed = []
    for i, (st, en, body) in enumerate(clean):
        if i + 1 < len(clean):
            nst = clean[i + 1][0]
            if en > nst:
                en = max(st + 0.35, nst - 0.04)
        if en - st < 0.25:
            en = st + 0.35
        fixed.append((st, en, body))
    out = []
    for idx, (st, en, body) in enumerate(fixed, 1):
        out.append(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{body}\n")
    srt_out.write_text("\n".join(out), encoding="utf-8")
    print(f"SRT {srt_out.name}: {len(fixed)} cues (styles={styles_count})", flush=True)


if __name__ == "__main__":
    # 1. BGM loops
    make_bgm_loop(SHARED / "bgm.mp3", ASSETS / "bgm_default_loop.ac3")
    for n in range(1, 9):
        make_bgm_loop(SHARED / "bgm" / f"EP{n:02d}.mp3", ASSETS / f"bgm_EP{n:02d}_loop.ac3")

    # 2. Locate sources and extract PGS + build SRTs
    def find_main(n):
        tag = f"][{n:02d}]["
        return next(p for p in src_root.glob("*.mkv") if tag in p.name)

    jobs = []
    for n in range(1, 9):
        key = f"EP{n:02d}"
        src = find_main(n)
        ass_sc = Path(rf"F:\BD海报墙_空之境界\BD1\videos") if n <= 5 else Path(r"F:\BD海报墙_空之境界\BD2\videos")
        sc_ass = next(ass_sc.glob(f"{key}_*.zh-CN.ass"))
        tc_ass = Path(str(sc_ass).replace(".zh-CN.ass", ".zh-TW.ass"))
        ass_to_srt(sc_ass, SUBS / f"{key}_sc.srt", prefer_styles=True)
        ass_to_srt(tc_ass, SUBS / f"{key}_tc.srt", prefer_styles=True)
        jobs.append((src, ASSETS / f"{key}_jpn.sup"))

    remix_src = next(p for p in src_root.glob("*.mkv") if "][Remix][" in p.name)
    remix_dir = Path(r"F:\BD海报墙_空之境界\BD2\videos")
    r_sc = next(remix_dir.glob("Remix*.zh-CN.ass"))
    r_tc = Path(str(r_sc).replace(".zh-CN.ass", ".zh-TW.ass"))
    ass_to_srt(r_sc, SUBS / "REMIX_sc.srt", prefer_styles=False)
    ass_to_srt(r_tc, SUBS / "REMIX_tc.srt", prefer_styles=False)
    jobs.append((remix_src, ASSETS / "REMIX_jpn.sup"))

    tok_src = next((src_root / "特典映像").glob("*.mkv"))
    jobs.append((tok_src, ASSETS / "TOKUTEN_jpn.sup"))

    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(lambda pair: extract_jpn_pgs(*pair), jobs))
    print("STATIC PREP DONE", flush=True)
