# -*- coding: utf-8 -*-
"""准备 v3 素材：
1) PC 主页「原生片头背景」mp4（H.264 8-bit，来自原盘 menu/*.mkv 黑白胶片片头）
2) BDMV 主页专属 BGM（SP 原生菜单原声，区别于 EP01）与各集详情 30s 精确循环 BGM
3) BDMV 特别收录（Bonus）影片流：原版菜单影像 MENU01-08/SPMENU、剧场礼仪短片 MANNER01-07（.264 + .ac3）
支持断点续跑。
"""
from pathlib import Path
import subprocess, glob, os, json, sys
from concurrent.futures import ThreadPoolExecutor

FF = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffprobe.exe"
SRC_ROOT = Path(glob.glob(r"F:\空之境界\*DBD-Raws*")[0])
SHARED = Path(r"F:\BD海报墙_空之境界\_shared_media")
ROOT = Path(r"F:\空之境界_BDMV主机版")
AG = ROOT / "assets_gen"
MEDIA = ROOT / "media"
PC_NATIVE = SHARED / "native_bg"
for d in (AG, MEDIA, PC_NATIVE):
    d.mkdir(parents=True, exist_ok=True)


def probe_json(p: Path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-of", "json", str(p)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return json.loads(out or "{}")


def find_ep_menu(ep: int) -> Path:
    tag = f"][{ep:02d}]["
    return next(p for p in (SRC_ROOT / "menu").glob("*.mkv") if tag in p.name)


def find_sp_menu() -> Path:
    return next(p for p in (SRC_ROOT / "menu").glob("*.mkv") if "][menu][SP][" in p.name or "][SP][" in p.name)


def find_pv(ep: int) -> Path:
    tag = f"][{ep:02d}]["
    return next(p for p in (SRC_ROOT / "PV").glob("*.mkv") if tag in p.name)


def encode_h264(src: Path, v_out: Path, a_out: Path, video_opts, audio_opts, done_json: Path | None = None):
    if v_out.exists() and v_out.stat().st_size > 1_000_000 and a_out.exists() and a_out.stat().st_size > 10_000:
        print(f"skip exists: {v_out.name}", flush=True)
        if done_json and not done_json.exists():
            done_json.write_text("{}", encoding="utf-8")
        return
    # separate video & audio passes avoid nvenc multi-output quirks
    cmd_v = [FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-an",
        "-vf", "scale=1920:1080", "-pix_fmt", "yuv420p",
        "-c:v", "h264_nvenc", "-preset", "p4", "-profile:v", "high", "-level:v", "4.1", "-rc", "vbr",
        "-b:v", "3.5M", "-maxrate", "7M", "-bufsize", "14M", "-g", "48", "-bf", "2", "-flags", "+cgop",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-video_track_timescale", "90000", "-r", "24000/1001", str(v_out)]
    subprocess.run(cmd_v, check=True)
    cmd_a = [FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn"] + audio_opts + [str(a_out)]
    subprocess.run(cmd_a, check=True)
    if done_json:
        done_json.write_text(json.dumps({"ok": True}), encoding="utf-8")
    print(f"encoded: {v_out.name} ({v_out.stat().st_size/1048576:.1f}MB) + {a_out.name}", flush=True)


def job_pc_native(ep_or_sp):
    if ep_or_sp == "SP":
        src, name = find_sp_menu(), "SP"
    else:
        src, name = find_ep_menu(ep_or_sp), f"EP{ep_or_sp:02d}"
    mp4 = PC_NATIVE / f"{name}.mp4"
    if mp4.exists() and mp4.stat().st_size > 10_000_000:
        print("skip pc native", name, flush=True)
        return
    tmp = PC_NATIVE / f"{name}.tmp.mp4"
    subprocess.run([
        FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0",
        "-vf", "scale=1920:1080", "-pix_fmt", "yuv420p",
        "-c:v", "h264_nvenc", "-preset", "p4", "-profile:v", "high", "-level:v", "4.1", "-rc", "vbr",
        "-b:v", "3.5M", "-maxrate", "7M", "-bufsize", "14M", "-g", "48",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-ar", "48000", "-movflags", "+faststart", str(tmp)
    ], check=True)
    os.replace(str(tmp), str(mp4))
    print(f"pc native done: {name}.mp4 {mp4.stat().st_size/1048576:.1f}MB", flush=True)


def make_bgm_exact_30s(src: Path, ss: float, out: Path):
    # Always regenerate so default & loops are exact 30.0s aligned with the 30s menu video loop
    cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", "30.0", "-i", str(src),
           "-af", "afade=t=in:st=0:d=0.5,afade=t=out:st=28.4:d=1.6",
           "-ac", "2", "-ar", "48000", "-c:a", "ac3", "-b:a", "256k", str(out)]
    subprocess.run(cmd, check=True)
    print(f"bgm 30s: {out.name} {out.stat().st_size//1024}KB", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    # 1. BGM (fast, run first)
    sp_menu = find_sp_menu()
    # Main menu BGM: SP native menu original soundtrack (not chapter 1!)
    make_bgm_exact_30s(sp_menu, 18.0, AG / "bgm_main_sp_loop.ac3")
    for n in range(1, 9):
        make_bgm_exact_30s(SHARED / "bgm" / f"EP{n:02d}.mp3", 0.0, AG / f"bgm_EP{n:02d}_loop.ac3")

    if mode == "bgm":
        sys.exit(0)

    tasks = []
    # 2. PC native bg
    # Note: original disc has no standalone EP08 menu video (EP08 uses SP menu video); skip MENU08 to avoid duplication
    for n in list(range(1, 8)) + ["SP"]:
        tasks.append(("pc", n))
    # 3. BDMV bonus streams: MENU01..07, SPMENU, MANNER01..07
    for n in range(1, 8):
        tasks.append(("menu", n))
    tasks.append(("menu", "SP"))
    for n in range(1, 8):
        tasks.append(("manner", n))

    def run_task(t):
        kind, val = t
        if kind == "pc":
            job_pc_native(val)
        elif kind == "menu":
            src = find_sp_menu() if val == "SP" else find_ep_menu(val)
            key = "SPMENU" if val == "SP" else f"MENU{val:02d}"
            encode_h264(src, MEDIA / f"{key}.264", MEDIA / f"{key}.ac3", [], ["-c:a", "ac3", "-b:a", "448k", "-ac", "6", "-ar", "48000"],
                        MEDIA / f"{key}.done.json")
        elif kind == "manner":
            src = find_pv(val)
            key = f"MANNER{val:02d}"
            encode_h264(src, MEDIA / f"{key}.264", MEDIA / f"{key}.ac3", ["-b:v", "5M"], ["-c:a", "ac3", "-b:a", "192k", "-ac", "2", "-ar", "48000"],
                        MEDIA / f"{key}.done.json")

    # Keep encode_h264 video bitrate override for manner (patch via wrapper below not needed; default 3.5M fine)
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(run_task, tasks))
    print("ALL V3 ASSETS PREPARED", flush=True)
