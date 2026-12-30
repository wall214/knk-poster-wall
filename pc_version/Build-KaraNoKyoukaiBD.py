# -*- coding: utf-8 -*-
"""
空之境界 BD 海报墙构建脚本：
- 同盘硬链接视频/字幕/原始扫图，不复制大文件
- 生成海报、画廊、HTML 菜单、m3u、autorun、ico、清单
- 不转码、不拆分视频
"""
import os
import re
import csv
import html
import shutil
from pathlib import Path
from urllib.parse import quote
from PIL import Image, ImageOps, ImageFilter, ImageChops, ImageEnhance

SOURCE_ROOT = Path(r"F:\空之境界")
OUT_ROOT = Path(r"F:\BD海报墙_空之境界")
GI_B = 1024 ** 3

TITLES = {
    "01": ("俯瞰风景", "Fukan Fuukei"),
    "02": ("杀人考察（前）", "Satsujin Kousatsu (Zen)"),
    "03": ("痛觉残留", "Tsuukaku Zanryuu"),
    "04": ("伽蓝之洞", "Garan no Dou"),
    "05": ("矛盾螺旋", "Mujun Rasen"),
    "06": ("忘却录音", "Boukyaku Rokuon"),
    "07": ("杀人考察（后）", "Satsujin Kousatsu (Kou)"),
    "08": ("终章", "Shuushou"),
}

BD1_EPS = {"01", "02", "03", "04", "05"}
DISC_LABEL = {1: "KNOK_BD1", 2: "KNOK_BD2"}
DISC_TITLE = {1: "空之境界 BD1 · 01–05", 2: "空之境界 BD2 · 06–08 / Remix / 特典"}


def lp(path) -> str:
    """Windows 长路径前缀。"""
    s = str(path)
    if os.name == "nt" and not s.startswith("\\\\?\\"):
        return "\\\\?\\" + os.path.abspath(s)
    return s


def ensure_dir(path: Path):
    os.makedirs(lp(path), exist_ok=True)


def link_file(src: Path, dst: Path):
    ensure_dir(dst.parent)
    if dst.exists():
        try:
            if dst.stat().st_size == src.stat().st_size:
                return "skip"
        except OSError:
            pass
        dst.unlink()
    try:
        os.link(lp(src), lp(dst))
        return "link"
    except OSError:
        shutil.copy2(src, dst)
        return "copy"


def url(path: str) -> str:
    return quote(path.replace("\\", "/"), safe="/")


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def parse_ep(name: str) -> str:
    m = re.search(r"\[(\d{2})\]", name)
    if m:
        return m.group(1)
    if "[Remix]" in name:
        return "Remix"
    if "[Tokuten]" in name:
        return "Tokuten"
    if "[SP]" in name:
        return "SP"
    return "Other"


def parse_kind(name: str) -> str:
    if "[menu]" in name.lower():
        return "menu"
    if "[pv]" in name.lower():
        return "pv"
    return "main"


def video_target_name(ep: str, kind: str) -> str:
    if ep in TITLES:
        cn, _ = TITLES[ep]
        if kind == "pv":
            return f"EP{ep}_{cn}_PV.mkv"
        if kind == "menu":
            return f"EP{ep}_{cn}_菜单影像.mkv"
        return f"EP{ep}_{cn}.mkv"
    if ep == "Remix":
        return "Remix_Gate_of_Seventh_Heaven.mkv"
    if ep == "Tokuten":
        return "Tokuten_特典映像.mkv"
    if ep == "SP":
        return "SP_菜单影像.mkv"
    return "Other.mkv"


def subtitle_target(video_target: str, lang: str) -> str:
    stem = video_target[:-4] if video_target.lower().endswith(".mkv") else video_target
    return f"{stem}.{lang}.ass"


def disc_of(ep: str) -> int:
    return 1 if ep in BD1_EPS else 2


def find_main_media_dir() -> Path:
    for dp, _, files in os.walk(lp(SOURCE_ROOT)):
        if any(f.lower().endswith(".mkv") for f in files):
            return Path(dp)
    raise FileNotFoundError("未找到 MKV 文件")


def find_scan_root() -> Path:
    for dp, dirs, _ in os.walk(lp(SOURCE_ROOT)):
        for d in dirs:
            if d == "Scans":
                return Path(dp) / d
    raise FileNotFoundError("未找到 Scans 目录")


def edge_bbox(im: Image.Image, threshold=28, dilate=13):
    rgb = im.convert("RGB")
    small = rgb.copy()
    small.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(small)
    edges = gray.filter(ImageFilter.FIND_EDGES)
    mask = edges.point(lambda p: 255 if p > threshold else 0)
    mask = mask.filter(ImageFilter.MaxFilter(dilate))
    bbox = mask.getbbox()
    if not bbox:
        return None
    sx = im.width / small.width
    sy = im.height / small.height
    x0, y0, x1, y1 = bbox
    return (
        max(0, int(x0 * sx)),
        max(0, int(y0 * sy)),
        min(im.width, int(x1 * sx)),
        min(im.height, int(y1 * sy)),
    )


def light_bbox(im: Image.Image, threshold=244):
    rgb = im.convert("RGB")
    small = rgb.copy()
    small.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(small)
    mask = gray.point(lambda p: 0 if p > threshold else 255)
    bbox = mask.getbbox()
    if not bbox:
        return None
    sx = im.width / small.width
    sy = im.height / small.height
    x0, y0, x1, y1 = bbox
    return (
        max(0, int(x0 * sx)),
        max(0, int(y0 * sy)),
        min(im.width, int(x1 * sx)),
        min(im.height, int(y1 * sy)),
    )


def crop_with_margin(im: Image.Image, bbox, margin_ratio=0.025):
    if not bbox:
        return im
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    mx, my = int(w * margin_ratio), int(h * margin_ratio)
    x0 = max(0, x0 - mx)
    y0 = max(0, y0 - my)
    x1 = min(im.width, x1 + mx)
    y1 = min(im.height, y1 + my)
    if x1 - x0 < im.width * 0.15 or y1 - y0 < im.height * 0.15:
        return im
    return im.crop((x0, y0, x1, y1))


def process_image(src: Path, dst: Path, mode: str = "web", max_side=1800):
    ensure_dir(dst.parent)
    with Image.open(lp(src)) as im:
        im = ImageOps.exif_transpose(im)
        if mode == "disc":
            im = crop_with_margin(im, light_bbox(im), 0.018)
        elif mode == "paper":
            im = crop_with_margin(im, light_bbox(im, 246), 0.018)
        elif mode == "photo":
            cropped = crop_with_margin(im, edge_bbox(im), 0.025)
            if cropped is not im:
                im = cropped
            im = ImageOps.autocontrast(im, cutoff=0.4)
            im = ImageEnhance.Color(im).enhance(1.06)
            im = ImageEnhance.Sharpness(im).enhance(1.08)
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        im.save(dst, "JPEG", quality=88, optimize=True, progressive=True)


def make_icon(src: Path, dst: Path):
    with Image.open(lp(src)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = crop_with_margin(im, light_bbox(im), 0.015)
        im = ImageOps.fit(im, (256, 256), Image.Resampling.LANCZOS)
        im.save(dst, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


def action_link(href: str, text: str, cls="btn", download=False):
    dl = ' download' if download else ''
    return f'<a class="{cls}" href="{url(href)}"{dl}>{esc(text)}</a>'


def render_card(ep: str, item: dict, poster_rel: str) -> str:
    if ep in TITLES:
        cn, romaji = TITLES[ep]
        title = f"EP{ep} · {cn}"
        sub = romaji
    elif ep == "Remix":
        title = "Remix · Gate of Seventh Heaven"
        sub = "剧场版总集篇 / Remix"
    elif ep == "Tokuten":
        title = "特典映像"
        sub = "Tokuten Eizo"
    elif ep == "SP":
        title = "SP 菜单影像"
        sub = "Special Menu"
    else:
        title = ep
        sub = ""

    main_href = item.get("main") or item.get("pv") or item.get("menu") or "#"
    buttons = []
    if item.get("main"):
        buttons.append(action_link(item["main"], "播放正片", "btn primary"))
    if item.get("pv"):
        buttons.append(action_link(item["pv"], "PV", "btn"))
    if item.get("menu"):
        buttons.append(action_link(item["menu"], "菜单影像", "btn"))
    if item.get("cn"):
        buttons.append(action_link(item["cn"], "简体字幕", "btn sub", True))
    if item.get("tw"):
        buttons.append(action_link(item["tw"], "繁日字幕", "btn sub", True))

    return f"""
    <article class="card" data-ep="{esc(ep)}">
      <a class="poster" href="{url(main_href)}" aria-label="{esc(title)}">
        <img src="{esc(poster_rel)}" alt="{esc(title)}海报" loading="lazy">
        <span class="play-badge">▶</span>
      </a>
      <div class="meta">
        <h2>{esc(title)}</h2>
        <p>{esc(sub)}</p>
        <div class="actions">{''.join(buttons)}</div>
      </div>
    </article>
    """


CSS = r"""
:root{--bg:#090a0f;--panel:#14151f;--panel2:#1d1f2d;--line:#2b2e42;--text:#f4f1f8;--muted:#aaa6bd;--accent:#b51f3a;--accent2:#e0445d;--gold:#d8c08a;}
*{box-sizing:border-box} html,body{margin:0;background:radial-gradient(circle at 20% 0%,#1b1830 0,#090a0f 48%,#050509 100%);color:var(--text);font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",system-ui,sans-serif}
a{color:inherit;text-decoration:none} .top{position:sticky;top:0;z-index:5;display:flex;gap:18px;align-items:center;justify-content:space-between;padding:18px 4vw;background:rgba(8,9,14,.86);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.brand h1{margin:0;font-size:clamp(22px,3vw,38px);letter-spacing:.08em;font-weight:900}.brand p{margin:4px 0 0;color:var(--muted);font-size:14px}.nav{display:flex;gap:10px;flex-wrap:wrap}.nav a{padding:10px 16px;border:1px solid var(--line);border-radius:999px;background:#151722;font-weight:700}.nav a:hover,.nav a:focus-visible{border-color:var(--accent2);outline:3px solid rgba(224,68,93,.28)}
.wrap{padding:30px 4vw 70px}.section-title{display:flex;align-items:baseline;gap:14px;margin:34px 0 18px}.section-title h2{margin:0;font-size:clamp(20px,2.2vw,30px)}.section-title span{color:var(--muted);font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:24px}.card{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:18px;overflow:hidden;box-shadow:0 16px 40px rgba(0,0,0,.34);transition:transform .18s ease,border-color .18s ease}.card:focus-within,.card:hover{transform:translateY(-4px);border-color:rgba(224,68,93,.72)}
.poster{position:relative;display:block;aspect-ratio:1/1;background:#0c0d14;overflow:hidden}.poster img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .25s ease}.poster:hover img{transform:scale(1.035)}.play-badge{position:absolute;right:16px;bottom:16px;width:54px;height:54px;border-radius:50%;display:grid;place-items:center;background:rgba(181,31,58,.92);color:white;font-size:20px;box-shadow:0 8px 24px rgba(0,0,0,.45);opacity:.92}
.meta{padding:16px 16px 18px}.meta h2{margin:0 0 6px;font-size:18px;line-height:1.35}.meta p{margin:0 0 14px;color:var(--muted);font-size:13px;min-height:18px}.actions{display:flex;flex-wrap:wrap;gap:8px}.btn{display:inline-flex;align-items:center;justify-content:center;min-height:36px;padding:7px 12px;border-radius:10px;border:1px solid var(--line);background:#222436;color:#ece9f6;font-size:13px;font-weight:700}.btn.primary{background:linear-gradient(135deg,var(--accent),#7e1027);border-color:#d43b55}.btn.sub{background:#171a27;color:#cfc8e8}.btn:hover,.btn:focus-visible{outline:3px solid rgba(224,68,93,.30);border-color:var(--accent2)}
.notice{margin:22px 0 0;padding:16px 18px;border:1px solid rgba(216,192,138,.32);background:rgba(216,192,138,.08);border-radius:14px;color:#e8ddbd;line-height:1.7;font-size:14px}.gallery-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}.shot{display:block;border-radius:14px;overflow:hidden;border:1px solid var(--line);background:#11131c}.shot img{width:100%;aspect-ratio:4/3;object-fit:cover;display:block}.shot span{display:block;padding:9px 11px;font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.footer{color:#77738a;font-size:12px;line-height:1.8;margin-top:42px;border-top:1px solid var(--line);padding-top:18px}
@media (max-width:700px){.grid{grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:14px}.wrap{padding:20px 14px 50px}.meta h2{font-size:15px}.btn{padding:6px 9px}}
"""

INDEX_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body>
<header class="top">
  <div class="brand"><h1>空之境界 · 海报墙</h1><p>__SUBTITLE__</p></div>
  <nav class="nav">
    <a href="index.html">剧集菜单</a>
    <a href="gallery.html">扫图画廊</a>
    <a href="playlist.m3u">顺序播放</a>
    <a href="文件清单.csv">文件清单</a>
  </nav>
</header>
<main class="wrap">
  <div class="notice">电视/盒子请用文件管理器或 Kodi、VLC、MX Player 打开本页；MKV 与 ASS 字幕的兼容程度取决于播放器。字幕已改成与正片相同文件名，多数播放器会自动加载。</div>
  <section>
    <div class="section-title"><h2>正片与关联影像</h2><span>点击海报播放，按钮可单独选择 PV、菜单影像和字幕</span></div>
    <div class="grid">__CARDS__</div>
  </section>
  __EXTRA__
  <div class="footer">
    本光盘为数据文件光盘，不是传统 DVD-Video 视频光盘；Windows 可运行 start.cmd，电视盒子建议直接浏览光盘并打开 index.html。<br>
    生成时间：__GENERATED__ · 卷标：__LABEL__
  </div>
</main>
<script>
document.addEventListener('keydown',function(e){
  var nodes=Array.prototype.slice.call(document.querySelectorAll('a,button'));
  var i=nodes.indexOf(document.activeElement);
  if(i<0)return;
  var cols=Math.max(1,Math.round(window.innerWidth/270));
  if(e.key==='ArrowRight'){e.preventDefault();nodes[Math.min(nodes.length-1,i+1)].focus();}
  if(e.key==='ArrowLeft'){e.preventDefault();nodes[Math.max(0,i-1)].focus();}
  if(e.key==='ArrowDown'){e.preventDefault();nodes[Math.min(nodes.length-1,i+cols)].focus();}
  if(e.key==='ArrowUp'){e.preventDefault();nodes[Math.max(0,i-cols)].focus();}
});
</script>
</body></html>
"""

GALLERY_TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · 扫图画廊</title><style>__CSS__</style></head>
<body><header class="top"><div class="brand"><h1>空之境界 · 扫图画廊</h1><p>实拍盒图已自动裁边增强；点击图片可查看原始扫描文件</p></div>
<nav class="nav"><a href="index.html">返回菜单</a></nav></header>
<main class="wrap">__GROUPS__</main></body></html>"""


def write_text(path: Path, text: str, encoding="utf-8"):
    ensure_dir(path.parent)
    with open(lp(path), "w", encoding=encoding, newline="\n") as f:
        f.write(text)


def main():
    if OUT_ROOT.exists():
        print(f"复用已有输出目录：{OUT_ROOT}")
    media_dir = find_main_media_dir()
    scan_root = find_scan_root()
    print(f"媒体目录: {media_dir}")
    print(f"扫图目录: {scan_root}")

    videos = []
    for dp, _, files in os.walk(lp(media_dir)):
        for fn in files:
            if not fn.lower().endswith(".mkv"):
                continue
            p = Path(dp) / fn
            ep, kind = parse_ep(fn), parse_kind(fn)
            target = video_target_name(ep, kind)
            videos.append({"ep": ep, "kind": kind, "src": p, "target": target, "size": p.stat().st_size})

    records = []
    grouped = {1: {}, 2: {}}
    playlist = {1: [], 2: []}

    for v in sorted(videos, key=lambda x: (disc_of(x["ep"]), x["ep"], x["kind"])):
        disc = disc_of(v["ep"])
        dst = OUT_ROOT / f"BD{disc}" / "videos" / v["target"]
        action = link_file(v["src"], dst)
        rec = {"disc": disc, "category": "video", "ep": v["ep"], "kind": v["kind"],
               "target": f"videos/{v['target']}", "size": v["size"], "source": str(v["src"]), "action": action}
        records.append(rec)

        item = grouped[disc].setdefault(v["ep"], {})
        if v["kind"] == "main":
            item["main"] = rec["target"]
            if v["ep"] in TITLES:
                playlist[disc].append((v["ep"], TITLES[v["ep"]][0], rec["target"]))
            elif v["ep"] == "Remix":
                playlist[disc].append(("Remix", "Gate of Seventh Heaven", rec["target"]))
            elif v["ep"] == "Tokuten":
                playlist[disc].append(("Tokuten", "特典映像", rec["target"]))
        elif v["kind"] == "pv":
            item["pv"] = rec["target"]
        elif v["kind"] == "menu":
            item["menu"] = rec["target"]

        base = v["src"].name[:-4]
        ass_names = [
            n for n in os.listdir(lp(v["src"].parent))
            if n.startswith(base) and n.lower().endswith(".ass")
        ]
        for ass_name in sorted(ass_names):
            ass = v["src"].parent / ass_name
            low = ass.name.lower()
            lang = "zh-CN" if ("scjp" in low or ".sc." in low or low.endswith(".sc.ass")) else "zh-TW"
            ass_target = subtitle_target(v["target"], lang)
            ass_dst = OUT_ROOT / f"BD{disc}" / "videos" / ass_target
            link_file(ass, ass_dst)
            item["cn" if lang == "zh-CN" else "tw"] = f"videos/{ass_target}"
            records.append({"disc": disc, "category": "subtitle", "ep": v["ep"], "kind": lang,
                            "target": f"videos/{ass_target}", "size": ass.stat().st_size,
                            "source": str(ass), "action": "link"})

    # 图片：海报、图标、网页画廊、原始扫图硬链接
    scan_files = []
    for dp, _, files in os.walk(lp(scan_root)):
        for fn in files:
            if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                p = Path(dp) / fn
                category = p.parent.name
                scan_files.append((category, p))

    poster_sources = {
        "01": ("Scan/Disc", "001.jpg", "disc"), "02": ("Scan/Disc", "002.jpg", "disc"),
        "03": ("Scan/Disc", "003.jpg", "disc"), "04": ("Scan/Disc", "004.jpg", "disc"),
        "05": ("Scan/Disc", "005.jpg", "disc"), "06": ("Scan/Disc", "006.jpg", "disc"),
        "07": ("Scan/Disc", "007.jpg", "disc"), "08": ("Scan/Disc", "008.jpg", "disc"),
        "Remix": ("Photo/Box", "001.jpg", "photo"),
        "Tokuten": ("Scan/Bonus Postcard", "001.jpg", "paper"),
        "SP": ("Scan/Disc", "008.jpg", "disc"),
    }

    for disc in (1, 2):
        bd = OUT_ROOT / f"BD{disc}"
        ensure_dir(bd / "posters")
        ensure_dir(bd / "gallery-files")
        ensure_dir(bd / "scans-original")
        ensure_dir(bd / "videos")

        eps = sorted(grouped[disc].keys(), key=lambda x: (x not in TITLES, x))
        for ep in eps:
            rel_cat, fn, mode = poster_sources.get(ep, ("Scan/Disc", "008.jpg", "disc"))
            src = scan_root / rel_cat / fn
            if not src.exists():
                continue
            poster_rel = f"posters/{ep}.jpg"
            process_image(src, bd / poster_rel, mode=mode, max_side=1400)

        icon_src = scan_root / "Scan/Disc" / ("001.jpg" if disc == 1 else "008.jpg")
        make_icon(icon_src, bd / "disc.ico")

        gallery_groups = {}
        for category, src in sorted(scan_files):
            rel_name = f"{category}__{src.stem}.jpg"
            web_dst = bd / "gallery-files" / rel_name
            mode = "photo" if category == "Box" else ("paper" if category in ("Bonus Postcard", "Ad") else "web")
            process_image(src, web_dst, mode=mode, max_side=1800)

            orig_rel = f"{category}/{src.name}"
            orig_dst = bd / "scans-original" / category / src.name
            link_file(src, orig_dst)
            gallery_groups.setdefault(category, []).append((rel_name, orig_rel, src.name))
            records.append({"disc": disc, "category": "scan", "ep": "", "kind": category,
                            "target": f"gallery-files/{rel_name}", "size": src.stat().st_size,
                            "source": str(src), "action": "image"})

        main_eps = [ep for ep in eps if ep in TITLES]
        extra_eps = [ep for ep in eps if ep not in TITLES]
        cards = []
        for ep in main_eps:
            poster = f"posters/{ep}.jpg" if (bd / "posters" / f"{ep}.jpg").exists() else "posters/SP.jpg"
            cards.append(render_card(ep, grouped[disc][ep], poster))

        extra_html = ""
        if extra_eps:
            extra_html = '<section><div class="section-title"><h2>其他影像</h2><span>Remix、特典与 SP 菜单</span></div><div class="grid">'
            for ep in extra_eps:
                poster = f"posters/{ep}.jpg" if (bd / "posters" / f"{ep}.jpg").exists() else "posters/SP.jpg"
                extra_html += render_card(ep, grouped[disc][ep], poster)
            extra_html += "</div></section>"

        generated = "2026-12-29"
        idx = INDEX_TEMPLATE.replace("__CSS__", CSS).replace("__TITLE__", DISC_TITLE[disc])
        idx = idx.replace("__SUBTITLE__", "BD-R 数据光盘 · 原画质 MKV · 外挂简繁字幕")
        idx = idx.replace("__CARDS__", "".join(cards))
        idx = idx.replace("__EXTRA__", extra_html)
        idx = idx.replace("__GENERATED__", generated).replace("__LABEL__", DISC_LABEL[disc])
        write_text(bd / "index.html", idx)

        groups_html = []
        labels = {
            "Box": "实拍外盒（自动裁边/增强）", "Disc": "碟面扫描", "Bonus Postcard": "特典明信片",
            "Ad": "广告/资料", "Visual Chronicle": "Visual Chronicle 画册",
        }
        for cat, items in gallery_groups.items():
            groups_html.append(f'<section><div class="section-title"><h2>{esc(labels.get(cat, cat))}</h2><span>{len(items)} 张</span></div><div class="gallery-grid">')
            for web, orig, name in items:
                groups_html.append(
                    f'<a class="shot" href="{url("scans-original/" + orig)}" target="_blank">'
                    f'<img loading="lazy" src="{url("gallery-files/" + web)}" alt="{esc(name)}">'
                    f'<span>{esc(name)}</span></a>'
                )
            groups_html.append("</div></section>")
        gal = GALLERY_TEMPLATE.replace("__CSS__", CSS).replace("__TITLE__", DISC_TITLE[disc])
        gal = gal.replace("__GROUPS__", "".join(groups_html))
        write_text(bd / "gallery.html", gal)

        m3u = ["#EXTM3U"]
        for ep, title, rel in playlist[disc]:
            m3u.append(f"#EXTINF:-1,{ep} {title}")
            m3u.append(rel)
        write_text(bd / "playlist.m3u", "\n".join(m3u) + "\n", "utf-8")

        write_text(bd / "start.cmd", '@echo off\r\nstart "" "%~dp0index.html"\r\n', "ascii")
        write_text(bd / "autorun.inf",
                   f"[AutoRun]\r\nopen=start.cmd\r\nicon=disc.ico\r\nlabel={DISC_TITLE[disc]}\r\n",
                   "utf-16")
        write_text(bd / "光盘使用说明.txt", f"""空之境界 BD{disc} 海报墙数据光盘

1. Windows 电脑：双击 start.cmd，或用浏览器打开 index.html。
2. 电视盒子：用文件管理器/Kodi/VLC/MX Player 浏览光盘，打开 index.html；若浏览器不能直接播放 MKV，请点击播放后选择外部播放器。
3. 字幕文件与正片同名，支持自动加载；也可以在卡片上手动下载字幕。
4. gallery.html 为扫图画廊，scans-original 内为原始扫描文件。
5. 本盘是数据光盘，不是普通 DVD 播放机菜单盘。

卷标：{DISC_LABEL[disc]}
""", "utf-8")

    manifest = OUT_ROOT / "文件清单.csv"
    with open(lp(manifest), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["disc", "category", "ep", "kind", "target", "size", "source", "action"])
        w.writeheader()
        w.writerows(records)

    for disc in (1, 2):
        shutil.copy2(manifest, OUT_ROOT / f"BD{disc}" / "文件清单.csv")

    print("\n=== 容量统计 ===")
    for disc in (1, 2):
        total = sum(r["size"] for r in records if r["disc"] == disc)
        print(f"BD{disc}: {total/GI_B:.2f} GiB ({total/1e9:.2f} GB)")
    print(f"清单: {manifest}")


if __name__ == "__main__":
    main()
