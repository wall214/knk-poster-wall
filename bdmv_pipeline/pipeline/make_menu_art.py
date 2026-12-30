from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import math, json

ROOT = Path(r"F:\空之境界_BDMV主机版")
ART = ROOT / "menu_art"
ART.mkdir(parents=True, exist_ok=True)
SHARED = Path(r"F:\BD海报墙_空之境界\_shared_media")
FONTS_SHARED = Path(r"F:\BD海报墙_空之境界\BD1\assets\fonts\NotoSerifSC-VF.ttf")

INK = (15, 13, 16)
PAPER = (242, 234, 223)
PAPER_DIM = (212, 202, 188)
GOLD = (203, 179, 138)
VERM = (212, 69, 63)
VERM_DARK = (184, 50, 50)

EP_INFO = {
    1: ("俯瞰风景", "Fukan Fuukei", "Thanatos."),
    2: ("杀人考察（前）", "Satsujin Kousatsu (Zen)", "...and nothing heart."),
    3: ("痛觉残留", "Tsuukaku Zanryuu", "ever cry, never life."),
    4: ("伽蓝之洞", "Garan no Dou", "garan-no-dou."),
    5: ("矛盾螺旋", "Mujun Rasen", "Paradox Paradigm."),
    6: ("忘却录音", "Boukyaku Rokuon", "Fairy Tale."),
    7: ("杀人考察（后）", "Satsujin Kousatsu (Kou)", "...not nothing heart."),
    8: ("终章", "Shuushou", "The Garden of sinners."),
}
CN_NUM = ["零", "一", "二", "三", "四", "五", "六", "七", "八"]
DUR_TEXT = {1: "50分09秒", 2: "60分01秒", 3: "57分24秒", 4: "45分21秒", 5: "1小时53分54秒", 6: "59分03秒", 7: "2小时00分00秒", 8: "33分04秒"}
DUR_SEC = {1: 3009.05, 2: 3601.64, 3: 3444.49, 4: 2721.76, 5: 6833.83, 6: 3543.58, 7: 7200.19, 8: 1984.32}
BGM_NAMES = {n: EP_INFO[n][0] for n in range(1, 9)}
BGM_NAMES[8] = "终章 · SP菜单原声"


def serif(size, weight=400):
    f = ImageFont.truetype(str(FONTS_SHARED), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def latin_italic(size):
    p = r"C:\Windows\Fonts\georgiai.ttf"
    if Path(p).exists():
        return ImageFont.truetype(p, size)
    return serif(size, 400)


def draw_tracked(d, xy, text, f, fill, tracking=2):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        w = d.textlength(ch, font=f)
        x += w + tracking


def text_center(d, cx, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text((cx - w / 2, y), text, font=f, fill=fill)


def make_base(bg_still: Path, disc_tag: str, bgm_label: str) -> Image.Image:
    W, H = 1920, 1080
    im = Image.new("RGBA", (W, H), INK + (255,))
    if bg_still.exists():
        art = Image.open(bg_still).convert("RGB")
        # cover crop to 1920x1080
        sw, sh = art.size
        scale = max(W / sw, H / sh)
        nw, nh = int(sw * scale), int(sh * scale)
        art = art.resize((nw, nh), Image.Resampling.LANCZOS).crop(((nw - W) // 2, (nh - H) // 2, (nw - W) // 2 + W, (nh - H) // 2 + H))
        art = ImageEnhance.Color(art).enhance(0.62).filter(ImageFilter.GaussianBlur(9))
        im = art.convert("RGBA")
        dark = Image.new("RGBA", (W, H), (12, 10, 13, 178))
        im.alpha_composite(dark)
    # top & bottom vignette bands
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

    # Corner hairline brackets
    for x, y, sx, sy in [(26, 26, 1, 1), (W - 26, 26, -1, 1), (26, H - 26, 1, -1), (W - 26, H - 26, -1, -1)]:
        d.line((x, y, x + 36 * sx, y), fill=GOLD + (110,), width=2)
        d.line((x, y, x, y + 36 * sy), fill=GOLD + (110,), width=2)

    # 2x2 seal 空 の / 境 界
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

    # Top right disc tag & BGM pill
    tag_f = serif(13, 400)
    tw = d.textlength(disc_tag, font=tag_f)
    d.text((1830 - tw, 46), disc_tag, font=tag_f, fill=PAPER_DIM + (230,))
    pill_text = f"♪ {bgm_label}"
    pf = serif(14, 400)
    pw = d.textlength(pill_text, font=pf) + 26
    d.rounded_rectangle((1830 - pw, 78, 1830, 112), radius=2, fill=(16, 12, 16, 165), outline=(203, 179, 138, 85), width=1)
    d.text((1830 - pw + 13, 86), pill_text, font=pf, fill=GOLD + (245,))
    return im


def draw_bottom_ornament(im: Image.Image, hint: str = "方向键选择 · Enter 确认 · Top Menu 返回菜单"):
    d = ImageDraw.Draw(im)
    y0 = 1000
    d.line((140, y0, 1780, y0), fill=GOLD + (140,), width=2)
    # symmetric cloud scroll curves via cubic bezier samples
    def bezier(p0, p1, p2, p3, n=40):
        pts = []
        for i in range(n + 1):
            t = i / n
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            yy = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            pts.append((x, yy))
        return pts

    cloud_l = (bezier((210, y0), (210, y0 - 18), (232, y0 - 22), (246, y0 - 8)) +
               bezier((246, y0 - 8), (252, y0 - 34), (292, y0 - 34), (298, y0 - 8)) +
               bezier((298, y0 - 8), (310, y0 - 20), (332, y0 - 12), (334, y0)))
    d.line(cloud_l, fill=GOLD + (165,), width=2)
    # mirror right
    cloud_r = [(1920 - x, y) for (x, y) in cloud_l]
    d.line(cloud_r, fill=GOLD + (165,), width=2)

    # center mystic eye + spiral (concentric rings + spiral, no crosshair)
    cx, cy = 960, y0
    d.ellipse((cx - 17, cy - 17, cx + 17, cy + 17), fill=INK + (255,), outline=GOLD + (225,), width=2)
    d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=GOLD + (100,), width=1)
    pts = []
    for i in range(120):
        t = 4.2 * math.pi * i / 120
        r = 0.4 + 0.66 * t
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    d.line(pts, fill=VERM + (245,), width=2)

    hf = serif(13, 400)
    text_center(d, cx, y0 + 24, hint, hf, GOLD + (175,))


def disc_image(n: int, size: int) -> Image.Image:
    src = Image.open(SHARED / "discs_jpg" / f"EP{n:02d}.jpg").convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((2, 2, size - 3, size - 3), fill=255)
    src.putalpha(mask)
    return src


def paste_disc(im: Image.Image, n: int, x: int, y: int, size: int, selected_style=False):
    # drop shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((x + 4, y + 20, x + size + 4, y + size + 24), fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(sh)
    im.alpha_composite(disc_image(n, size), (x, y))
    d = ImageDraw.Draw(im)
    # gold rim + inner subtle ring
    d.ellipse((x + 1, y + 1, x + size - 2, y + size - 2), outline=(235, 220, 195, 130), width=2)
    if selected_style:
        pad = 16
        d.ellipse((x - pad, y - pad, x + size + pad, y + size + pad), outline=VERM + (200,), width=2)
        d.ellipse((x - pad + 5, y - pad + 5, x + size + pad - 5, y + size + pad - 5), outline=GOLD + (110,), width=1)


class MenuPageArt:
    def __init__(self, name: str, im: Image.Image):
        self.name = name
        self.im = im
        self.items = []  # list of button specs for OpenBDAuth builder

    def add_underline_btn(self, bid, kind, label_text, cx, y_underline, w, dpad=None, target=None, film_key=None, content_ref=None):
        # Draw label_text centered at y_underline - 48 (font size 30 default handled by caller usually; this helper draws generic 28px)
        pass

    def add_bar(self, bid, kind, cx, y_bar, w, target=None, film_key=None, content_ref=None):
        self.items.append({
            "id": bid, "kind": kind, "position": [int(round(cx - w / 2)), int(y_bar)], "size": [int(w), 6],
            "target": target, "film_key": film_key, "content_ref": content_ref,
        })

    def save(self):
        p = ART / f"{self.name}.png"
        self.im.convert("RGB").save(p)
        return str(p)


def build_main_art(page_id, disc_tag, bgm_text, eps, bonus=False):
    im = make_base(SHARED / "bg" / f"still_EP{eps[0]:02d}.jpg", disc_tag, bgm_text)
    d = ImageDraw.Draw(im)
    art = MenuPageArt(page_id, im)
    text_center(d, 960, 134, "THE GARDEN OF SINNERS · CHAPTER SELECTION", latin_italic(15), GOLD + (230,))
    text_center(d, 960, 160, "轻触光盘 · 开启章回", serif(17, 400), PAPER_DIM + (225,))

    n = len(eps)
    dsize = 244 if n == 5 else 290
    gap = 56 if n == 5 else 95
    total = n * dsize + (n - 1) * gap
    sx = (1920 - total) // 2
    ty = 350 if n == 5 else 326
    disc_bids = []
    for i, ep in enumerate(eps):
        x = sx + i * (dsize + gap)
        cx = x + dsize // 2
        paste_disc(im, ep, x, ty, dsize)
        text_center(d, cx, ty + dsize + 22, f"Chapter {ep:02d}", latin_italic(14), GOLD + (235,))
        title, _, _ = EP_INFO[ep]
        text_center(d, cx, ty + dsize + 50, title, serif(23, 500), PAPER + (255,))
        bid = f"{page_id}_disc_{ep}"
        art.add_bar(bid, "nav", cx, ty + dsize + 96, 176, target=f"detail_EP{ep:02d}")
        disc_bids.append((bid, cx))

    # bottom interactive / hint area above ornament
    bonus_bid = None
    if bonus:
        text_center(d, 960, 858, "特别收录 · 特典与 Remix", serif(24, 500), PAPER + (250,))
        bonus_bid = f"{page_id}_extras_btn"
        art.add_bar(bonus_bid, "nav", 960, 902, 280, target="extras_menu")
    else:
        text_center(d, 960, 868, "按 1 – 5 数字键或方向键切换光盘 · 圆碟选中后按 Enter 进入章节菜单", serif(16, 400), PAPER_DIM + (195,))

    # explicit dpad mapping by centers
    all_pts = [(b, cx, ty + dsize / 2) for (b, cx) in disc_bids]
    for i, (bid, cx) in enumerate(disc_bids):
        it = next(x for x in art.items if x["id"] == bid)
        left_id = disc_bids[(i - 1) % n][0]
        right_id = disc_bids[(i + 1) % n][0]
        down_id = bonus_bid if bonus_bid else bid
        it["dpad"] = {"left": left_id, "right": right_id, "up": bid, "down": down_id}
    if bonus_bid:
        it = next(x for x in art.items if x["id"] == bonus_bid)
        first_d = disc_bids[len(disc_bids) // 2][0]
        it["dpad"] = {"up": first_d, "down": disc_bids[0][0], "left": disc_bids[0][0], "right": disc_bids[-1][0]}

    draw_bottom_ornament(im)
    art.save()
    return art


def build_detail_art(ep: int, disc_tag: str):
    title, en, sub_en = EP_INFO[ep]
    bgm_label = f"专属原声 · {BGM_NAMES[ep]}"
    im = make_base(SHARED / "bg" / f"still_EP{ep:02d}.jpg", disc_tag, bgm_label)
    d = ImageDraw.Draw(im)
    page_id = f"detail_EP{ep:02d}"
    art = MenuPageArt(page_id, im)

    paste_disc(im, ep, 150, 286, 500, selected_style=True)
    text_center(d, 400, 818, f"Chapter {ep:02d}", latin_italic(17), GOLD + (240,))
    text_center(d, 400, 848, title, serif(28, 500), PAPER + (255,))

    # right column
    rx = 830
    d.line((rx, 170, rx + 42, 170), fill=VERM + (255,), width=3)
    d.text((rx + 56, 157), f"第{CN_NUM[ep]}章 · CHAPTER {ep:02d}", font=serif(19, 500), fill=GOLD + (255,))
    draw_tracked(d, (rx - 4, 196), title, serif(78, 600), (251, 243, 232, 255), tracking=6)
    d.text((rx, 300), en, font=latin_italic(25), fill=PAPER_DIM + (240,))
    d.text((rx, 338), sub_en, font=latin_italic(21), fill=GOLD + (245,))
    d.line((rx, 382, 1770, 382), fill=GOLD + (130,), width=1)
    meta = f"片长 {DUR_TEXT[ep]} · 1080p H.264 · 原声 5.1 · 简/繁/日 PGS 字幕"
    d.text((rx, 400), meta, font=serif(17, 400), fill=PAPER_DIM + (230,))

    # 3 main action buttons
    actions = [
        ("act_play", f"▶  播放本篇        PLAY", "nav", "film_play", None),
        ("act_seg", f"▤  分段播放        SEGMENTS", "nav", "seg_menu", None),
        ("act_back", f"◀  返回光盘阵列    BACK", "nav", "back_main", None),
    ]
    action_ys_label = [448, 540, 632]
    action_bids = []
    for i, ((bid, label, kind, tkey, cref), ly) in enumerate(zip(actions, action_ys_label)):
        draw_tracked(d, (rx + 10, ly), label, serif(31, 500), PAPER + (255,), tracking=1)
        bid_full = f"{page_id}_{bid}"
        target = f"FILM:EP{ep:02d}" if tkey == "film_play" else (f"seg_EP{ep:02d}" if tkey == "seg_menu" else "MAIN")
        art.add_bar(bid_full, kind, rx + 270, ly + 56, 540, target=target)
        action_bids.append(bid_full)

    # subtitle selector row
    d.line((rx, 724, 1770, 724), fill=GOLD + (70,), width=1)
    d.text((rx, 736), "字幕选择（点选后按「播放本篇」生效，默认简中开启）", font=serif(16, 400), fill=GOLD + (230,))
    sub_opts = [
        ("sub_sc", "简中", "s_sc"),
        ("sub_tc", "繁中", "s_tc"),
        ("sub_jp", "日文", "s_jp"),
        ("sub_off", "关闭", "OFF"),
    ]
    sub_bids = []
    sub_cxs = [rx + 80, rx + 250, rx + 420, rx + 590]
    for (sbid, stxt, cref), cx in zip(sub_opts, sub_cxs):
        f_sub = serif(24, 500)
        w = d.textlength(stxt, font=f_sub)
        d.text((cx - w / 2, 770), stxt, font=f_sub, fill=PAPER + (255,))
        bid_full = f"{page_id}_{sbid}"
        art.add_bar(bid_full, "subtitle", cx, 812, 150, film_key=f"EP{ep:02d}", content_ref=cref)
        sub_bids.append(bid_full)

    # BGM status note
    d.text((rx, 862), f"♪ 菜单音乐：{BGM_NAMES[ep]} 专属菜单原声（正片播放时自动停止）", font=serif(16, 400), fill=PAPER_DIM + (200,))

    # explicit dpad grid mapping
    a0, a1, a2 = action_bids
    s0, s1, s2, s3 = sub_bids
    dmap = {
        a0: {"up": s0, "down": a1, "left": a0, "right": a0},
        a1: {"up": a0, "down": a2, "left": a1, "right": a1},
        a2: {"up": a1, "down": s0, "left": a2, "right": a2},
        s0: {"up": a2, "down": a0, "left": s3, "right": s1},
        s1: {"up": a2, "down": a0, "left": s0, "right": s2},
        s2: {"up": a2, "down": a0, "left": s1, "right": s3},
        s3: {"up": a2, "down": a0, "left": s2, "right": s0},
    }
    for it in art.items:
        it["dpad"] = dmap[it["id"]]

    draw_bottom_ornament(im, "Enter 确认按钮 · 字幕点选后自动记忆于本次播放")
    art.save()
    return art


def fmt_hm(sec: float) -> str:
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def build_seg_art(ep: int, disc_tag: str):
    title, en, _ = EP_INFO[ep]
    im = make_base(SHARED / "bg" / f"still_EP{ep:02d}.jpg", disc_tag, f"分段原声 · {title}")
    d = ImageDraw.Draw(im)
    page_id = f"seg_EP{ep:02d}"
    art = MenuPageArt(page_id, im)
    draw_tracked(d, (140, 152), f"分段播放 · {title}", serif(48, 600), PAPER + (255,), tracking=3)
    d.text((142, 226), f"{en}  —  SEGMENT SELECTION", font=latin_italic(22), fill=GOLD + (240,))
    d.text((142, 268), "六段均分起播，点选任一时间段立即从该时间点播放；当前字幕随设定生效。", font=serif(18, 400), fill=PAPER_DIM + (225,))

    nums = ["壹", "贰", "叁", "肆", "伍", "陆"]
    dur = DUR_SEC[ep]
    col_x = [280, 1060]
    row_y = [346, 498, 650]
    bids_grid = []
    for s in range(6):
        st = int(dur * s // 6)
        en_t = int(dur * (s + 1) // 6)
        r, c = divmod(s, 2)
        x, y = col_x[c], row_y[r]
        d.text((x, y), nums[s], font=serif(30, 600), fill=VERM + (255,))
        d.text((x + 52, y), f"{fmt_hm(st)} – {fmt_hm(en_t)}", font=serif(29, 500), fill=PAPER + (255,))
        d.text((x + 290, y + 4), "播放 →", font=serif(21, 400), fill=GOLD + (235,))
        bid = f"{page_id}_s{s+1}"
        art.add_bar(bid, "chapter", x + 280, y + 56, 560, film_key=f"EP{ep:02d}", content_ref=f"seg{s+1}")
        bids_grid.append(bid)

    text_center(d, 960, 826, "◀ 返回本集菜单", serif(28, 500), PAPER + (255,))
    back_bid = f"{page_id}_back"
    art.add_bar(back_bid, "nav", 960, 880, 300, target=f"detail_EP{ep:02d}")

    # explicit grid dpad: bids_grid index r*2+c
    def b_at(r, c):
        return bids_grid[(r % 3) * 2 + (c % 2)]
    for s in range(6):
        r, c = divmod(s, 2)
        it = next(x for x in art.items if x["id"] == bids_grid[s])
        it["dpad"] = {
            "up": b_at(r - 1, c), "down": b_at(r + 1, c) if r < 2 else back_bid,
            "left": bids_grid[r * 2], "right": bids_grid[r * 2 + 1],
        }
    bit = next(x for x in art.items if x["id"] == back_bid)
    bit["dpad"] = {"up": bids_grid[4], "down": bids_grid[0], "left": bids_grid[4], "right": bids_grid[5]}

    draw_bottom_ornament(im, "点选时间段播放 · 上下左右方向键切换段落")
    art.save()
    return art


def build_extras_art(disc_tag: str):
    im = make_base(SHARED / "bg" / "slide_2.jpg" if (SHARED / "bg" / "slide_2.jpg").exists() else SHARED / "bg" / "still_EP06.jpg", disc_tag, "默认菜单原声")
    d = ImageDraw.Draw(im)
    art = MenuPageArt("extras_menu", im)
    draw_tracked(d, (160, 164), "特别收录 · EXTRA FEATURES", serif(50, 600), PAPER + (255,), tracking=3)
    d.line((160, 246, 1760, 246), fill=GOLD + (130,), width=1)

    # Left buttons, right descriptions
    d.text((220, 338), "▶  Remix · Gate of Seventh Heaven", font=serif(34, 500), fill=PAPER + (255,))
    art.add_bar("extras_play_remix", "nav", 220 + 350, 412, 700, target="FILM:REMIX")

    d.text((220, 526), "▶  特典映像 · 特别收录短片", font=serif(34, 500), fill=PAPER + (255,))
    art.add_bar("extras_play_tokuten", "nav", 220 + 350, 600, 700, target="FILM:TOKUTEN")

    d.text((220, 726), "◀  返回光盘阵列", font=serif(32, 500), fill=PAPER + (255,))
    art.add_bar("extras_back_main", "nav", 220 + 230, 798, 460, target="MAIN")

    # Right descriptions panel text
    tx = 1060
    d.text((tx, 330), "Remix · 总集篇特别剪辑", font=serif(22, 500), fill=GOLD + (250,))
    d.text((tx, 370), "时长约 61 分钟 · 内建简/繁中字与日文 PGS 字幕", font=serif(17, 400), fill=PAPER_DIM + (230,))
    d.text((tx, 526), "特典映像 · 原盘特典内容", font=serif(22, 500), fill=GOLD + (250,))
    d.text((tx, 566), "时长约 49 分钟 · 原声原画收录", font=serif(17, 400), fill=PAPER_DIM + (230,))
    d.text((tx, 726), "播放结束后自动返回本菜单", font=serif(17, 400), fill=GOLD + (210,))

    b0, b1, b2 = "extras_play_remix", "extras_play_tokuten", "extras_back_main"
    dmap = {
        b0: {"up": b2, "down": b1, "left": b0, "right": b0},
        b1: {"up": b0, "down": b2, "left": b1, "right": b1},
        b2: {"up": b1, "down": b0, "left": b2, "right": b2},
    }
    for it in art.items:
        it["dpad"] = dmap[it["id"]]

    draw_bottom_ornament(im, "Enter 开始播放 · Top Menu 返回海报墙主页")
    art.save()
    return art


def render_spec():
    pages = {}
    pages["main_bd1"] = build_main_art("main_bd1", "DISC 1 · 01 – 05", "默认菜单主题配乐", [1, 2, 3, 4, 5], bonus=False)
    for ep in range(1, 6):
        pages[f"detail_EP{ep:02d}"] = build_detail_art(ep, "DISC 1 · 01 – 05")
        pages[f"seg_EP{ep:02d}"] = build_seg_art(ep, "DISC 1 · 01 – 05")

    pages["main_bd2"] = build_main_art("main_bd2", "DISC 2 · 06 – 08", "默认菜单主题配乐", [6, 7, 8], bonus=True)
    for ep in range(6, 9):
        pages[f"detail_EP{ep:02d}"] = build_detail_art(ep, "DISC 2 · 06 – 08")
        pages[f"seg_EP{ep:02d}"] = build_seg_art(ep, "DISC 2 · 06 – 08")
    pages["extras_menu"] = build_extras_art("DISC 2 · EXTRA")

    spec = {}
    for k, art in pages.items():
        spec[k] = {"image": str(ART / f"{k}.png"), "buttons": art.items}
    (ROOT / "menu_art_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Rendered menu art pages:", len(spec), flush=True)
    return spec


if __name__ == "__main__":
    render_spec()
