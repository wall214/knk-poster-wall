# -*- coding: utf-8 -*-
"""生成透明底 UI 叠加层，与 PV 动态视频合成带完整 UI 的菜单背景流（修复 PV 挡住导航 UI）"""
from pathlib import Path
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

import make_menu_art as mma
from PIL import Image, ImageDraw

SHARED = mma.SHARED
UI_DIR = ROOT / "menu_art_ui"
UI_DIR.mkdir(parents=True, exist_ok=True)

GOLD = mma.GOLD
VERM_DARK = mma.VERM_DARK
PAPER = mma.PAPER
PAPER_DIM = mma.PAPER_DIM
serif = mma.serif
latin_italic = mma.latin_italic
draw_tracked = mma.draw_tracked


def make_base_ui_only(bg_still, disc_tag, bgm_label, dark_alpha=95):
    W, H = 1920, 1080
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 半透明暗化衬底：压暗底层 PV 保证文字清晰，但让 PV 动态透出
    dark = Image.new("RGBA", (W, H), (12, 10, 13, dark_alpha))
    im.alpha_composite(dark)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(0, 160, 4):
        a = int(110 * (1 - y / 160))
        gd.rectangle((0, y, W, y + 4), fill=(10, 8, 11, a))
    for y in range(880, H, 4):
        a = int(150 * ((y - 880) / (H - 880)))
        gd.rectangle((0, y, W, y + 4), fill=(10, 8, 11, a))
    im.alpha_composite(grad)
    d = ImageDraw.Draw(im)

    for x, y, sx, sy in [(26, 26, 1, 1), (W - 26, 26, -1, 1), (26, H - 26, 1, -1), (W - 26, H - 26, -1, -1)]:
        d.line((x, y, x + 36 * sx, y), fill=GOLD + (110,), width=2)
        d.line((x, y, x, y + 36 * sy), fill=GOLD + (110,), width=2)

    sx, sy, sz = 50, 36, 52
    d.rectangle((sx, sy, sx + sz, sy + sz), fill=VERM_DARK + (255,), outline=(240, 215, 190, 200), width=1)
    d.line((sx + sz // 2, sy + 4, sx + sz // 2, sy + sz - 4), fill=(255, 236, 214, 150), width=1)
    d.line((sx + 4, sy + sz // 2, sx + sz - 4, sy + sz // 2), fill=(255, 236, 214, 150), width=1)
    f_seal = serif(15, 600)
    cells = [("空", sx, sy), ("の", sx + sz // 2, sy), ("境", sx, sy + sz // 2), ("界", sx + sz // 2, sy + sz // 2)]
    for ch, cx, cy in cells:
        bb = d.textbbox((0, 0), ch, font=f_seal)
        cw, ch_h = bb[2] - bb[0], bb[3] - bb[1]
        d.text((cx + (sz // 2 - cw) / 2 - bb[0], cy + (sz // 2 - ch_h) / 2 - bb[1]), ch, font=f_seal, fill=(255, 246, 238, 255))

    draw_tracked(d, (118, 32), "空之境界", serif(33, 600), PAPER + (255,), tracking=7)
    d.text((119, 83), "the Garden of sinners", font=latin_italic(15), fill=GOLD + (235,))

    tag_f = serif(13, 400)
    tw = d.textlength(disc_tag, font=tag_f)
    d.text((1830 - tw, 46), disc_tag, font=tag_f, fill=PAPER_DIM + (230,))
    pill_text = f"♪ {bgm_label}"
    pf = serif(14, 400)
    pw = d.textlength(pill_text, font=pf) + 26
    d.rounded_rectangle((1830 - pw, 78, 1830, 112), radius=2, fill=(16, 12, 16, 165), outline=(203, 179, 138, 85), width=1)
    d.text((1830 - pw + 13, 86), pill_text, font=pf, fill=GOLD + (245,))
    return im


def save_rgba(self):
    p = UI_DIR / f"{self.name}.png"
    self.im.save(p)  # 保持 RGBA
    return str(p)


mma.make_base = lambda bg_still, disc_tag, bgm_label: make_base_ui_only(bg_still, disc_tag, bgm_label, 95)
mma.MenuPageArt.save = save_rgba

pages = {}
pages["main_bd1"] = mma.build_main_art("main_bd1", "DISC 1 · 01 – 05", "默认菜单主题配乐", [1, 2, 3, 4, 5], bonus=False)
for ep in range(1, 6):
    pages[f"detail_EP{ep:02d}"] = mma.build_detail_art(ep, "DISC 1 · 01 – 05")
    pages[f"seg_EP{ep:02d}"] = mma.build_seg_art(ep, "DISC 1 · 01 – 05")
pages["main_bd2"] = mma.build_main_art("main_bd2", "DISC 2 · 06 – 08", "默认菜单主题配乐", [6, 7, 8], bonus=True)
for ep in range(6, 9):
    pages[f"detail_EP{ep:02d}"] = mma.build_detail_art(ep, "DISC 2 · 06 – 08")
    pages[f"seg_EP{ep:02d}"] = mma.build_seg_art(ep, "DISC 2 · 06 – 08")
pages["extras_menu"] = mma.build_extras_art("DISC 2 · EXTRA")
print(f"UI overlay PNGs written: {len(pages)}", flush=True)

# 合成带 UI 的动态背景视频流
FFMPEG = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
OUT_DIR = ROOT / "assets_gen" / "menu_bg"
JOBS = [("main_bd1", 1, 12, True), ("main_bd2", 6, 12, True), ("extras_menu", 8, 20, False)]
for ep in range(1, 9):
    JOBS.append((f"detail_EP{ep:02d}", ep, 4, False))
    JOBS.append((f"seg_EP{ep:02d}", ep, 34, False))


def compose_one(j):
    pk, ep, ss, soft = j
    pv = SHARED / f"EP{ep:02d}_pv.mp4"
    ui = UI_DIR / f"{pk}.png"
    tmp_out = OUT_DIR / f"{pk}.tmp.264"
    final_out = OUT_DIR / f"{pk}.264"
    if soft:
        bvf = "scale=1920:1080,gblur=sigma=14,eq=brightness=-0.06:saturation=0.85"
    else:
        bvf = "scale=1920:1080,eq=brightness=-0.04:contrast=1.0:saturation=0.95"
    fc = f"[0:v]{bvf}[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]"
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", str(ss), "-i", str(pv), "-loop", "1", "-i", str(ui),
        "-t", "30", "-an", "-filter_complex", fc, "-map", "[v]",
        "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq",
        "-profile:v", "high", "-level:v", "4.1",
        "-rc", "vbr", "-b:v", "8M", "-maxrate", "14M", "-bufsize", "24M",
        "-g", "24", "-bf", "2", "-flags", "+cgop",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-video_track_timescale", "90000", "-r", "24000/1001",
        str(tmp_out),
    ]
    subprocess.run(cmd, check=True)
    os.replace(str(tmp_out), str(final_out))
    return pk, final_out.stat().st_size


with ThreadPoolExecutor(max_workers=4) as ex:
    for pk, sz in ex.map(compose_one, JOBS):
        print(f"composed {pk}: {sz/1048576:.1f}MB", flush=True)
print("ALL UI+PV COMPOSED BG VIDEOS DONE", flush=True)
