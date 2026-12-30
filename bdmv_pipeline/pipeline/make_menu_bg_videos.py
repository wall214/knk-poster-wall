# -*- coding: utf-8 -*-
"""为 HDMV 菜单页生成 30s 循环动态背景视频流（.264，1080p23.976，NVENC）"""
from pathlib import Path
import subprocess, json, os, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(r"F:\空之境界_BDMV主机版")
SHARED = Path(r"F:\BD海报墙_空之境界\_shared_media")
FFMPEG = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffprobe.exe"
OUT_DIR = ROOT / "assets_gen" / "menu_bg"
OUT_DIR.mkdir(parents=True, exist_ok=True)

JOBS = []
# 主页：PV 柔焦动态背景（不抢圆碟主体）
JOBS.append(("main_bd1", SHARED / "EP01_pv.mp4", 12, True))
JOBS.append(("main_bd2", SHARED / "EP06_pv.mp4", 12, True))
JOBS.append(("extras_menu", SHARED / "EP08_pv.mp4", 20, True))
for ep in range(1, 9):
    JOBS.append((f"detail_EP{ep:02d}", SHARED / f"EP{ep:02d}_pv.mp4", 4, False))
    JOBS.append((f"seg_EP{ep:02d}", SHARED / f"EP{ep:02d}_pv.mp4", 34, False))


def encode_one(job):
    pk, src, ss, soft = job
    out = OUT_DIR / f"{pk}.264"
    if out.exists() and out.stat().st_size > 500_000:
        return pk, "cached", out.stat().st_size
    if soft:
        vf = "scale=1920:1080,gblur=sigma=16,eq=brightness=-0.16:contrast=1.05:saturation=0.85,fps=24000/1001,format=yuv420p"
    else:
        vf = "scale=1920:1080,eq=brightness=-0.11:contrast=0.95:saturation=0.92,fps=24000/1001,format=yuv420p"
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", str(ss), "-i", str(src), "-t", "30", "-an",
        "-vf", vf,
        "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq",
        "-profile:v", "high", "-level:v", "4.1",
        "-rc", "vbr", "-b:v", "8M", "-maxrate", "14M", "-bufsize", "24M",
        "-g", "24", "-bf", "2", "-flags", "+cgop",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-video_track_timescale", "90000", "-r", "24000/1001",
        str(out),
    ]
    subprocess.run(cmd, check=True)
    # 校验帧数与时长
    info = json.loads(subprocess.check_output([
        FFPROBE, "-v", "error", "-count_frames", "-select_streams", "v:0",
        "-show_entries", "stream=nb_read_frames,r_frame_rate,width,height,profile,level",
        "-of", "json", str(out)
    ], text=True))["streams"][0]
    return pk, f"frames={info.get('nb_read_frames')} {info['width']}x{info['height']} {info['r_frame_rate']}", out.stat().st_size


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as ex:
        for pk, st, sz in ex.map(encode_one, JOBS):
            print(f"{pk}: {st} size={sz/1048576:.1f}MB", flush=True)
    print("ALL MENU BG VIDEOS DONE", flush=True)
