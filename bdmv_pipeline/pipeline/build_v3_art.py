# -*- coding: utf-8 -*-
"""v3 菜单美术与动态背景生成：
- 主页 BGM 标签改为原生主题菜单原声；BD1 主页也加特别收录入口（指向 extras_menu）；BD2 指向 extras_bd2_1
- 新增 4 个特别收录分页（各 5 行大按钮 + 底部导航，方便十字键操作）：
  BD1: extras_menu (MENU01-05), extras_menu_2 (MANNER01-05)
  BD2: extras_bd2_1 (REMIX, TOKUTEN, SPMENU, MANNER06, MANNER07), extras_bd2_2 (MENU06, MENU07)
- 仅更新 menu_art_spec.json 中对应键并合成对应 .264 菜单背景流（不动其他页）
"""
from pathlib import Path
import sys, os, json, subprocess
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


def make_base_ui_only(disc_tag, bgm_label, dark_alpha=95):
    W, H = 1920, 1080
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(Image.new("RGBA", (W, H), (12, 10, 13, dark_alpha)))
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
    self.im.save(p)
    return str(p)


# Patch mma to draw transparent UI overlay on top of a still (static fallback PNG); compose step uses RGBA UI
orig_make_base = mma.make_base
orig_save = mma.MenuPageArt.save
UI_RGBA_MODE = False


def hybrid_make_base(bg_still, disc_tag, bgm_label):
    if UI_RGBA_MODE:
        return make_base_ui_only(disc_tag, bgm_label, 95)
    return orig_make_base(bg_still, disc_tag, bgm_label)


def hybrid_save(self):
    if UI_RGBA_MODE:
        return save_rgba(self)
    return orig_save(self)


mma.make_base = hybrid_make_base
mma.MenuPageArt.save = hybrid_save

# Patch build_main_art label for bonus button via small override: temporarily wrap text_center? Simpler: custom main builder reusing mma and editing bonus text via new helper.
orig_build_main = mma.build_main_art


def make_main_v3(page_id, disc_tag, eps, bonus_target):
    # Build main art with UI (respects UI_RGBA_MODE); bonus button text patched below in draw
    orig_tc = mma.text_center
    state = {"in_bonus_text": False}

    def tc_spy(d, cx, y, text, f, fill):
        if text == "特别收录 · 特典与 Remix":
            text = "特别收录 · 特典、原生片头与附赠短片"
        return orig_tc(d, cx, y, text, f, fill)

    mma.text_center = tc_spy
    art = orig_build_main(page_id, disc_tag, "原生主题菜单原声", eps, bonus=True)
    mma.text_center = orig_tc
    if bonus_target != "extras_menu":
        for it in art.items:
            if it.get("target") == "extras_menu":
                it["target"] = bonus_target
    # update spec target on the art object before saving
    if UI_RGBA_MODE:
        # save with modified spec (art.save already ran inside build_main_art before target patch, so re-save)
        art.save()
    return art


def make_extras_v3(page_id, disc_tag, heading, entries, prev_target, next_target, notes, right_title):
    """entries: list of (film_key, title, desc), max 5"""
    im = mma.make_base(SHARED / "bg" / "still_EP06.jpg", disc_tag, "原生主题菜单原声")
    d = ImageDraw.Draw(im)
    art = mma.MenuPageArt(page_id, im)
    draw_tracked(d, (150, 158), heading, serif(44, 600), PAPER + (255,), tracking=2)
    d.line((150, 234, 1770, 234), fill=GOLD + (130,), width=1)

    bids = []
    n = len(entries)
    for i, (fk, title, desc) in enumerate(entries):
        yt = 276 + i * 104
        d.text((170, yt), f"▶  {title}", font=serif(30, 500), fill=PAPER + (255,))
        d.text((174, yt + 44), desc, font=serif(16, 400), fill=PAPER_DIM + (220,))
        cx = 170 + 480
        art.add_bar(f"{page_id}_play_{i+1}", "nav", cx, yt + 80, 960, target=f"FILM:{fk}")
        bids.append(f"{page_id}_play_{i+1}")

    # Right notes panel
    tx = 1260
    d.text((tx, 284), right_title, font=serif(23, 500), fill=GOLD + (250,))
    for j, line in enumerate(notes):
        d.text((tx, 336 + j * 38), line, font=serif(17, 400), fill=PAPER_DIM + (235,))

    # Bottom nav buttons
    navs = []
    if prev_target is not None:
        navs.append(("prev", "◀  上一页", prev_target, 380))
    else:
        navs.append(("back", "◀  返回光盘阵列", "MAIN", 380))
    navs.append(("home", "光盘海报墙", "MAIN", 880))
    if next_target is not None:
        navs.append(("next", "下一页  ▶", next_target, 1380))
    else:
        navs.append(("back2", "返回光盘阵列", "MAIN", 1380))

    # De-duplicate MAIN targets on single page: keep left prev/back and right next/home clean
    clean_navs = []
    if prev_target is not None and next_target is not None:
        clean_navs = [("prev", "◀  上一页", prev_target, 380), ("home", "返回光盘阵列", "MAIN", 880), ("next", "下一页  ▶", next_target, 1380)]
    elif prev_target is None and next_target is not None:
        clean_navs = [("home", "◀  返回光盘阵列", "MAIN", 480), ("next", "下一页  ▶", next_target, 1180)]
    else:
        clean_navs = [("prev", "◀  上一页", prev_target, 480), ("home", "返回光盘阵列  ▶", "MAIN", 1180)]

    nav_bids = []
    for key, label, tgt, cx in clean_navs:
        bid = f"{page_id}_{key}_btn"
        f = serif(24, 500)
        mma.text_center(d, cx, 846, label, f, PAPER + (255,))
        art.add_bar(bid, "nav", cx, 898, 360, target=tgt)
        nav_bids.append(bid)

    # dpad mapping: vertical columns -> playback buttons at x~650, nav at bottom
    left_col = bids
    for i, b in enumerate(bids):
        up = bids[(i - 1) % n] if n > 1 else nav_bids[0]
        down = bids[(i + 1) % n] if i + 1 < n else nav_bids[-1]
        right = b
        left = b
        it = next(x for x in art.items if x["id"] == b)
        it["dpad"] = {"up": up, "down": down, "left": left, "right": right}
    # map nav buttons cleanly
    for idx, bid in enumerate(nav_bids):
        it = next(x for x in art.items if x["id"] == bid)
        it["dpad"] = {
            "left": nav_bids[max(0, idx - 1)],
            "right": nav_bids[min(len(nav_bids) - 1, idx + 1)],
            "up": bids[-1] if bids else bid,
            "down": bid,
        }

    mma.draw_bottom_ornament(im, "Enter 播放所选特典 · 方向键选择 · Top Menu 返回海报墙主页")
    art.save()
    return art


if __name__ == "__main__":
    # 1. Static RGB art for menu_art/{key}.png (fallback + preview)
    UI_RGBA_MODE = False
    m1 = make_main_v3("main_bd1", "DISC 1 · 01 – 05", [1, 2, 3, 4, 5], "extras_menu")
    m2 = make_main_v3("main_bd2", "DISC 2 · 06 – 08", [6, 7, 8], "extras_bd2_1")

    spec_new = {}
    e_bd1_1 = [
        ("MENU01", "原版片头 · 第一章 俯瞰风景", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 7 分钟 · 原生配乐"),
        ("MENU02", "原版片头 · 第二章 杀人考察（前）", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 7.5 分钟 · 原生配乐"),
        ("MENU03", "原版片头 · 第三章 痛觉残留", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 6.8 分钟 · 原生配乐"),
        ("MENU04", "原版片头 · 第四章 伽蓝之洞", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 6.5 分钟 · 原生配乐"),
        ("MENU05", "原版片头 · 第五章 矛盾螺旋", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 8.5 分钟 · 原生配乐"),
    ]
    e_bd1_2 = [
        ("MANNER01", "附赠短片 · 剧场礼仪 01（俯瞰风景）", "原盘 PV 目录附赠粘土动画短片 · 片长约 47 秒 · 原生音轨"),
        ("MANNER02", "附赠短片 · 剧场礼仪 02（杀人考察前）", "原盘 PV 目录附赠粘土动画短片 · 片长约 56 秒 · 原生音轨"),
        ("MANNER03", "附赠短片 · 剧场礼仪 03（痛觉残留）", "原盘 PV 目录附赠粘土动画短片 · 片长约 59 秒 · 原生音轨"),
        ("MANNER04", "附赠短片 · 剧场礼仪 04（伽蓝之洞）", "原盘 PV 目录附赠粘土动画短片 · 片长约 65 秒 · 原生音轨"),
        ("MANNER05", "附赠短片 · 剧场礼仪 05（矛盾螺旋）", "原盘 PV 目录附赠粘土动画短片 · 片长约 63 秒 · 原生音轨"),
    ]
    e_bd2_1 = [
        ("REMIX", "Remix · Gate of Seventh Heaven", "总集篇特别剪辑 · 时长约 61 分钟 · 内建简/繁中字与日文 PGS 字幕"),
        ("TOKUTEN", "特典映像 · Tokuten Eizo", "原盘映像特典 · 时长约 49 分钟 · 原生原声收录"),
        ("SPMENU", "SP 菜单动态影像 · Special Disc", "特别碟原生菜单动态影像（黑白胶片片头）· 片长约 7.9 分钟"),
        ("MANNER06", "附赠短片 · 剧场礼仪 06（忘却录音）", "原盘 PV 目录附赠粘土动画短片 · 片长约 69 秒 · 原生音轨"),
        ("MANNER07", "附赠短片 · 剧场礼仪 07（杀人考察后）", "原盘 PV 目录附赠粘土动画短片 · 片长约 83 秒 · 原生音轨"),
    ]
    e_bd2_2 = [
        ("MENU06", "原版片头 · 第六章 忘却录音", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 7.5 分钟 · 原生配乐"),
        ("MENU07", "原版片头 · 第七章 杀人考察（后）", "原生 BD 菜单动态影像 · 黑白胶片分格片头 · 片长约 7.3 分钟 · 原生配乐"),
    ]

    spec_path = ROOT / "menu_art_spec.json"
    spec_all = json.loads(spec_path.read_text(encoding="utf-8"))
    arts_objs = [
        m1, m2,
        make_extras_v3("extras_menu", "DISC 1 · EXTRA 1/2", "特别收录 · 原版片头影像（上）", e_bd1_1, None, "extras_menu_2",
                        ["收录第 01 – 05 章原生菜单动态影像", "正是主页「原生片头背景」中的黑白片头原片", "含原生 5.1 配乐，可直接播放欣赏", "播放完自动返回光盘海报墙主页"], "原生片头档案"),
        make_extras_v3("extras_menu_2", "DISC 1 · EXTRA 2/2", "特别收录 · 附赠粘土短片", e_bd1_2, "extras_menu", None,
                        ["收录原盘附赠的剧场礼仪粘土动画短片", "角色 Q 版小剧场，片长约 1 分钟/部", "原生日语原声", "播放完自动返回光盘海报墙主页"], "剧场附赠短片"),
        make_extras_v3("extras_bd2_1", "DISC 2 · EXTRA 1/2", "特别收录 · 特典映像与短片", e_bd2_1, None, "extras_bd2_2",
                        ["收录总集篇 Remix 与原盘特典映像", "另含 SP 特别碟菜单动态影像", "以及第 06 – 07 章剧场礼仪附赠短片", "播放完自动返回光盘海报墙主页"], "特别收录一览"),
        make_extras_v3("extras_bd2_2", "DISC 2 · EXTRA 2/2", "特别收录 · 原版片头影像（下）", e_bd2_2, "extras_bd2_1", None,
                        ["收录第 06 – 07 章原生菜单动态影像", "第 08 章《终章》原盘无独立菜单片", "第 08 章对应 SP 特别碟片头已在上页", "播放完自动返回光盘海报墙主页"], "原生片头档案"),
    ]
    for art in arts_objs:
        spec_all[art.name] = {"image": str(ROOT / "menu_art" / f"{art.name}.png"), "buttons": art.items}

    # 2. Transparent RGBA UI overlays: re-run the builders under UI_RGBA_MODE into UI_DIR
    UI_RGBA_MODE = True
    make_main_v3("main_bd1", "DISC 1 · 01 – 05", [1, 2, 3, 4, 5], "extras_menu")
    make_main_v3("main_bd2", "DISC 2 · 06 – 08", [6, 7, 8], "extras_bd2_1")
    make_extras_v3("extras_menu", "DISC 1 · EXTRA 1/2", "特别收录 · 原版片头影像（上）", e_bd1_1, None, "extras_menu_2",
                    ["收录第 01 – 05 章原生菜单动态影像", "正是主页「原生片头背景」中的黑白片头原片", "含原生 5.1 配乐，可直接播放欣赏", "播放完自动返回光盘海报墙主页"], "原生片头档案")
    make_extras_v3("extras_menu_2", "DISC 1 · EXTRA 2/2", "特别收录 · 附赠粘土短片", e_bd1_2, "extras_menu", None,
                    ["收录原盘附赠的剧场礼仪粘土动画短片", "角色 Q 版小剧场，片长约 1 分钟/部", "原生日语原声", "播放完自动返回光盘海报墙主页"], "剧场附赠短片")
    make_extras_v3("extras_bd2_1", "DISC 2 · EXTRA 1/2", "特别收录 · 特典映像与短片", e_bd2_1, None, "extras_bd2_2",
                    ["收录总集篇 Remix 与原盘特典映像", "另含 SP 特别碟菜单动态影像", "以及第 06 – 07 章剧场礼仪附赠短片", "播放完自动返回光盘海报墙主页"], "特别收录一览")
    make_extras_v3("extras_bd2_2", "DISC 2 · EXTRA 2/2", "特别收录 · 原版片头影像（下）", e_bd2_2, "extras_bd2_1", None,
                    ["收录第 06 – 07 章原生菜单动态影像", "第 08 章《终章》原盘无独立菜单片", "第 08 章对应 SP 特别碟片头已在上页", "播放完自动返回光盘海报墙主页"], "原生片头档案")
    UI_RGBA_MODE = False

    # Update button positions into spec for main pages too (they were already added in static step with patched target)
    # Note: make_main_v3 patched target AFTER orig_build_main saved PNG; in static mode PNG text unaffected by target, spec items from m1/m2 were saved above - refresh them:
    spec_all["main_bd1"]["buttons"] = m1.items
    spec_all["main_bd2"]["buttons"] = m2.items
    spec_path.write_text(json.dumps(spec_all, ensure_ascii=False, indent=2), encoding="utf-8")
    print("menu_art_spec.json updated with v3 pages:", len(spec_all), flush=True)

    # 3. Compose .264 menu background videos for updated pages only
    FFMPEG = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
    OUT_DIR = ROOT / "assets_gen" / "menu_bg"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    JOBS = [
        ("main_bd1", 1, 12, True),
        ("main_bd2", 6, 12, True),
        ("extras_menu", 3, 16, False),
        ("extras_menu_2", 4, 18, False),
        ("extras_bd2_1", 8, 20, False),
        ("extras_bd2_2", 6, 20, False),
    ]

    def compose_one(j):
        pk, ep, ss, soft = j
        pv = SHARED / f"EP{ep:02d}_pv.mp4"
        ui = UI_DIR / f"{pk}.png"
        tmp_out = OUT_DIR / f"{pk}.tmp.264"
        final_out = OUT_DIR / f"{pk}.264"
        bvf = "scale=1920:1080,gblur=sigma=14,eq=brightness=-0.06:saturation=0.85" if soft else "scale=1920:1080,eq=brightness=-0.04:contrast=1.0:saturation=0.95"
        fc = f"[0:v]{bvf}[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]"
        cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
               "-ss", str(ss), "-i", str(pv), "-loop", "1", "-i", str(ui),
               "-t", "30", "-an", "-filter_complex", fc, "-map", "[v]",
               "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq",
               "-profile:v", "high", "-level:v", "4.1", "-rc", "vbr", "-b:v", "8M", "-maxrate", "14M", "-bufsize", "24M",
               "-g", "24", "-bf", "2", "-flags", "+cgop",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
               "-video_track_timescale", "90000", "-r", "24000/1001", str(tmp_out)]
        subprocess.run(cmd, check=True)
        os.replace(str(tmp_out), str(final_out))
        return pk, final_out.stat().st_size

    with ThreadPoolExecutor(max_workers=3) as ex:
        for pk, sz in ex.map(compose_one, JOBS):
            print(f"composed v3 {pk}: {sz/1048576:.1f}MB", flush=True)
    print("V3 ART AND BG COMPOSE DONE", flush=True)
