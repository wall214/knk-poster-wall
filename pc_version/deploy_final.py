from pathlib import Path
import os, json, shutil, subprocess, csv

root = next(Path(r"F:\空之境界").glob("*DBD-Raws*"))
stage_root = Path(r"F:\BD海报墙_空之境界")
shared = stage_root / "_shared_media"
tools = stage_root / "_tools"
proj = Path(r"C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat")
ffmpeg = tools / "ffmpeg" / "bin" / "ffmpeg.exe"

meta = json.loads((shared / "meta.json").read_text(encoding="utf-8"))

# 1. High-res 1920 wide background stills from main features
bg_dir = shared / "bg"
bg_dir.mkdir(parents=True, exist_ok=True)
slide_picks = [(8, 260), (7, 1200), (3, 2500), (1, 2100), (6, 2900), (5, 2400)]
item_still_t = {1: 1400, 2: 2100, 3: 2500, 4: 1300, 5: 2400, 6: 2900, 7: 1200, 8: 260}

def ep_src(n):
    return next(p for p in root.glob("*.mkv") if f"][{n:02d}][" in p.name)

def grab(src, sec, out):
    if out.exists() and out.stat().st_size > 20000:
        return
    subprocess.run([str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-ss", str(sec), "-i", str(src), "-frames:v", "1", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-q:v", "2", str(out)], check=True)

for i, (n, t) in enumerate(slide_picks, 1):
    grab(ep_src(n), t, bg_dir / f"slide_{i:02d}.jpg")
for n, t in item_still_t.items():
    grab(ep_src(n), t, bg_dir / f"still_EP{n:02d}.jpg")

bonus_thumb_dir = shared / "bonus_thumbs"
bonus_thumb_dir.mkdir(exist_ok=True)
grab(next(p for p in root.glob("*.mkv") if "][Remix][" in p.name), 700, bonus_thumb_dir / "Remix.jpg")
grab(next((root / "特典映像").glob("*.mkv")), 600, bonus_thumb_dir / "Tokuten.jpg")
sp_menu_src = next(p for p in (root / "menu").glob("*.mkv") if "][SP][" in p.name)
grab(sp_menu_src, 210, bonus_thumb_dir / "SP.jpg")

def link_or_copy(src, dst):
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        if os.path.samefile(src, dst):
            return
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)

def link_tree(src_dir, dst_dir):
    src_dir, dst_dir = Path(src_dir), Path(dst_dir)
    for p in src_dir.rglob("*"):
        rel = p.relative_to(src_dir)
        target = dst_dir / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            link_or_copy(p, target)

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

def find_video(videos_dir, n):
    tag = f"EP{n:02d}_"
    cands = [p for p in videos_dir.glob(f"{tag}*.mkv") if "_菜单影像" not in p.name and "_PV" not in p.name]
    return cands[0] if cands else None

def find_menu(videos_dir, n):
    tag = f"EP{n:02d}_"
    cands = [p for p in videos_dir.glob(f"{tag}*_菜单影像.mkv")]
    if cands:
        return cands[0]
    sp = videos_dir / "SP_菜单影像.mkv"
    return sp if sp.exists() else None

template = (proj / "menu_template.html").read_text(encoding="utf-8")

# Lightweight high-quality JPG disc art for fast cold-start menu loading
discs_jpg = shared / "discs_jpg"
discs_jpg.mkdir(exist_ok=True)
for n in range(1, 9):
    jpg_out = discs_jpg / f"EP{n:02d}.jpg"
    if not jpg_out.exists() or jpg_out.stat().st_mtime < (shared / "discs" / f"EP{n:02d}.png").stat().st_mtime:
        subprocess.run([str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-i", str(shared / "discs" / f"EP{n:02d}.png"), "-vf", "scale=900:900", "-q:v", "2", str(jpg_out)], check=True)

def safe_unlink(p):
    p = Path(p)
    if p.exists() or p.is_symlink():
        if p.is_symlink() or p.is_junction():
            raise RuntimeError(f"Refuse to delete link reparse point: {p}")
        p.unlink()

discs_spec = {
    "BD1": {"label": "空之境界BD1", "tag_label": "DISC 1 · 01 – 05", "eps": [1,2,3,4,5], "page": "空之境界 BD1 · 01–05"},
    "BD2": {"label": "空之境界BD2", "tag_label": "DISC 2 · 06 – 08", "eps": [6,7,8], "page": "空之境界 BD2 · 06–08"},
}

for tag, spec in discs_spec.items():
    sdir = stage_root / tag
    sdir.mkdir(parents=True, exist_ok=True)
    vdir = sdir / "videos"
    # player & runtime assets
    link_tree(tools / "mpv", sdir / "player" / "mpv")
    link_tree(tools / "mpv_uosc", sdir / "player" / "mpv_uosc")
    (sdir / "播放器设置.txt").write_text(
        "# 播放器选择：auto（默认：优先调用本机 mpv-lazy 含滤镜/uosc 界面，其次用盘内自带 uosc 版 mpv）\n"
        "# 也可填 builtin（只用盘内自带播放器）或填某个 mpv.exe 的完整路径，例如 D:\\mpv-lazy\\mpv.exe\n"
        "auto\n", encoding="utf-8-sig")
    # Per-episode dedicated menu BGM tracks (extracted & loudness-normalized from original BD menu audio)
    bgm_target_dir = sdir / "assets" / "bgm"
    bgm_target_dir.mkdir(parents=True, exist_ok=True)
    keep_bgm = {f"EP{n:02d}.mp3" for n in spec["eps"]}
    for old_bgm in bgm_target_dir.glob("*.mp3"):
        if old_bgm.name not in keep_bgm:
            safe_unlink(old_bgm)
    for n in spec["eps"]:
        ep_mp3 = shared / "bgm" / f"EP{n:02d}.mp3"
        assert ep_mp3.exists(), f"missing normalized bgm {ep_mp3}"
        link_or_copy(ep_mp3, bgm_target_dir / f"EP{n:02d}.mp3")
    link_tree(shared / "fonts", sdir / "player" / "fonts")
    for test_left in ("menu_host_v3_test.exe", "index_test.html"):
        tp = sdir / test_left
        if tp.exists():
            try: tp.unlink()
            except Exception: pass
    safe_unlink(sdir / "menu_host.exe")
    shutil.copy2(tools / "menu_host.exe", sdir / "menu_host.exe")
    (sdir / "KNOKAI_TAG.txt").write_text(tag, encoding="ascii")
    link_or_copy("C:/Windows/Fonts/NotoSerifSC-VF.ttf", sdir / "assets" / "fonts" / "NotoSerifSC-VF.ttf")
    link_or_copy(shared / "bgm.mp3", sdir / "assets" / "bgm.mp3")
    # Keep only this disc's referenced previews, manner shorts and clean disc art; drop unused legacy *_PV.mkv hardlinks
    own_pv = {f"EP{n:02d}.mp4" for n in spec["eps"]}
    own_manner = {f"manner_{n:02d}.mp4" for n in spec["eps"] if n <= 7}
    for old_png in (sdir / "assets" / "discs").glob("*.png"):
        safe_unlink(old_png)
    for n in range(1, 9):
        link_or_copy(discs_jpg / f"EP{n:02d}.jpg", sdir / "assets" / "discs" / f"EP{n:02d}.jpg")
        link_or_copy(bg_dir / f"still_EP{n:02d}.jpg", sdir / "assets" / "stills" / f"still_EP{n:02d}.jpg")
    for p in list((sdir / "media" / "pv").glob("*.mp4")):
        if p.name not in own_pv:
            safe_unlink(p)
    for n in spec["eps"]:
        link_or_copy(shared / f"EP{n:02d}_pv.mp4", sdir / "media" / "pv" / f"EP{n:02d}.mp4")
    for p in list((sdir / "media" / "bonus_manner").glob("*.mp4")):
        if p.name not in own_manner:
            safe_unlink(p)
    for n in spec["eps"]:
        if n <= 7:
            link_or_copy(shared / "manner" / f"manner_{n:02d}.mp4", sdir / "media" / "bonus_manner" / f"manner_{n:02d}.mp4")
    removed_pvs = 0
    for p in list(vdir.glob("*_PV.mkv")):
        safe_unlink(p)
        removed_pvs += 1
    print(f"{tag} removed legacy *_PV.mkv hardlinks: {removed_pvs}", flush=True)
    for i in range(1, 7):
        link_or_copy(bg_dir / f"slide_{i:02d}.jpg", sdir / "assets" / "bg" / f"slide_{i:02d}.jpg")
    for bn in ("Remix", "Tokuten", "SP"):
        link_or_copy(bonus_thumb_dir / f"{bn}.jpg", sdir / "assets" / "bonus" / f"{bn}.jpg")
    # Native original menu film intros (B&W vertical-strip footage) for switchable homepage background
    native_bg_dir = sdir / "assets" / "native_bg"
    native_bg_dir.mkdir(parents=True, exist_ok=True)
    native_bg = []
    native_names = [f"EP{n:02d}" for n in spec["eps"] if n != 8] + (["SP"] if tag == "BD2" else [])
    keep_native = {f"{nm}.mp4" for nm in native_names}
    for old_f in native_bg_dir.glob("*.mp4"):
        if old_f.name not in keep_native:
            safe_unlink(old_f)
    for nm in native_names:
        src_mp4 = shared / "native_bg" / f"{nm}.mp4"
        assert src_mp4.exists(), f"missing native bg clip {src_mp4}"
        link_or_copy(src_mp4, native_bg_dir / f"{nm}.mp4")
        lbl = f"SP 特别碟原生片头" if nm == "SP" else f"第{int(nm[2:]):02d}章 原生片头"
        native_bg.append({"id": nm, "label": lbl, "src": f"assets/native_bg/{nm}.mp4"})

    items = []
    for n in spec["eps"]:
        ep_key = f"EP{n:02d}"
        title, en, sub_en = EP_INFO[n]
        vp = find_video(vdir, n)
        mp = find_menu(vdir, n)
        dur = meta[ep_key]["duration"]
        items.append({
            "id": ep_key, "num": f"{n:02d}", "title": title, "en": en, "subEn": sub_en,
            "kindEn": f"CHAPTER {f'{n:02d}'}",
            "disc": f"assets/discs/{ep_key}.jpg",
            "menuLabel": "SP 菜单影像" if n == 8 else "菜单影像",
            "still": f"assets/stills/still_{ep_key}.jpg",
            "pv": f"media/pv/{ep_key}.mp4",
            "pvNote": "正片片段预览 · 剪自本集正片",
            "video": vp.relative_to(sdir).as_posix() if vp else "",
            "menu": mp.relative_to(sdir).as_posix() if mp else "",
            "duration": dur, "durText": f"{int(dur//60)}分{int(dur%60):02d}秒"
        })

    bonus = []
    if tag == "BD2":
        remix_v = next(vdir.glob("Remix*.mkv"), None)
        tok_v = next(vdir.glob("Tokuten*.mkv"), None)
        sp_v = vdir / "SP_菜单影像.mkv"
        if remix_v:
            bonus.append({"id": "Remix", "title": "Remix · Gate of Seventh Heaven", "sub": f"总集篇映像 · 片长约 {int(meta['Remix']['duration']//60)} 分钟 · 支持简/繁字幕", "thumb": "assets/bonus/Remix.jpg", "video": remix_v.relative_to(sdir).as_posix()})
        if tok_v:
            bonus.append({"id": "Tokuten", "title": "特典映像 · Tokuten Eizo", "sub": f"映像特典 · 片长约 {int(meta['Tokuten']['duration']//60)} 分钟", "thumb": "assets/bonus/Tokuten.jpg", "video": tok_v.relative_to(sdir).as_posix()})
        if sp_v.exists():
            bonus.append({"id": "SP", "title": "SP 菜单影像", "sub": "特别碟原版菜单动态影像", "thumb": "assets/bonus/SP.jpg", "video": sp_v.relative_to(sdir).as_posix()})
    # Append theater-manner bonus shorts belonging to this disc's chapter range (原盘 PV 目录实际为礼仪附赠短片)
    for n in spec["eps"]:
        if n <= 7:
            ep_key = f"EP{n:02d}"
            mf = sdir / "media" / "bonus_manner" / f"manner_{n:02d}.mp4"
            if mf.exists():
                bonus.append({"id": f"Manner{n:02d}", "title": f"附赠短片 · 剧场礼仪 {n:02d}（{EP_INFO[n][0]}）", "sub": "剧场附赠粘土短片 · 原盘 PV 目录收录（非正片预告）", "thumb": f"assets/stills/still_{ep_key}.jpg", "video": mf.relative_to(sdir).as_posix()})

    menu_data = {
        "tag": tag, "tagLabel": spec["tag_label"], "label": spec["label"],
        "slideshow": [f"assets/bg/slide_{i:02d}.jpg" for i in range(1, 7)],
        "items": items, "bonus": bonus, "nativeBg": native_bg, "autoBgWhenSelected": False
    }

    gallery_items = []
    cat_map = {"Ad": "广告", "Bonus Postcard": "明信片", "Box": "外盒", "Disc": "碟面", "Visual Chronicle": "画册"}
    for gp in sorted((sdir / "gallery-files").glob("*.jpg")):
        parts = gp.name[:-4].split("__", 1)
        if len(parts) == 2:
            cat_en, num = parts
            full = f"scans-original/{cat_en}/{num}.jpg"
            cat_cn = cat_map.get(cat_en, "扫图")
            if Path(sdir / full).exists():
                gallery_items.append({"cat": cat_cn, "name": f"{cat_cn} {num}", "thumb": gp.relative_to(sdir).as_posix(), "full": full})
    gallery_data = {"items": gallery_items}

    html = template.replace("__PAGE_TITLE__", spec["page"]).replace("__DISC_TAG__", spec["tag_label"]).replace("__MENU_DATA__", json.dumps(menu_data, ensure_ascii=False)).replace("__GALLERY_DATA__", json.dumps(gallery_data, ensure_ascii=False))
    (sdir / "index.html").write_text(html, encoding="utf-8")
    (sdir / "gallery.html").write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=index.html">', encoding="utf-8")
    (sdir / "start.cmd").write_text('@echo off\r\nstart "" "%~dp0menu_host.exe"\r\n', encoding="gbk")
    autorun = f'[autorun]\r\nopen=menu_host.exe\r\nicon=disc.ico\r\nlabel={spec["label"]}\r\nshell\\open=打开海报墙菜单\r\nshell\\open\\command=menu_host.exe\r\n'
    (sdir / "autorun.inf").write_text("\ufeff" + autorun, encoding="utf-8")
    readme = f"""空之境界 BD 数据光盘海报墙（{spec['label']}）
==============================================

【Windows 电脑：打开菜单】
1. 挂载 ISO（或插入刻录好的光盘）后，双击光盘根目录的 menu_host.exe（或 start.cmd）。
   如系统弹出“自动播放”，直接选择“打开海报墙菜单”。
2. 菜单会自动在 Microsoft Edge 独立干净窗口中打开（每盘独立配置目录）。
   菜单窗口已自动禁用所有浏览器扩展插件（包含 IDM 下载扩展，避免弹出“下载该视频”浮标与插件弹窗），
   并禁用了浏览器同步提示、开启自动播放权限；视频元素已屏蔽右键另存与下载按钮。
   若窗口未弹出，请双击 start.cmd。
3. 播放正片使用独立播放器全屏播放，播放时海报墙自动最小化，关闭播放器后海报墙自动恢复。
   - 默认优先调用本机已配置的 mpv-lazy（D:\\mpv-lazy\\mpv.exe）：自带 uosc 现代化播放界面、
     底部进度条缩略图预览（thumbfast）、右键中文增强菜单（可切换滤镜、着色器、字幕/音轨、倍速等）。
   - 在没有 mpv-lazy 的电脑（如其他未安装播放器的电脑）上，无需任何额外安装，会自动使用盘内自带的
     便携 mpv + uosc 美化界面与缩略图预览（player/mpv + player/mpv_uosc），已开启自动硬件解码并内置字幕字体。
     盘内模式附加键：F1 开关去色带，F2 开关 FSRCNNX 画质增强着色器（按 F2 后若显卡偏旧略有负载，再按一次即可关闭）。
   - 可通过光盘根目录「播放器设置.txt」修改默认选择（auto / builtin / 指定 mpv.exe 完整路径）。
   已内置字幕字体（player/fonts），不需要另装 HEVC 解码器或字幕软件，原片 HEVC-10bit 画质与 FLAC 原声保持不变。

【菜单操作】
- 鼠标悬停光盘：光盘旋转并弹出放大。
- 点击光盘：背景切换为该集正片片段预览循环（剪自本集正片，非原盘预告 PV），光盘转到中心偏左，
  右侧出现「播放这集 / 查看PV」及底部「选集」快捷按钮。其他光盘会变暗排列在主光盘下方的快捷行，可直接点击换集（不会与主光盘重叠）。
- 查看PV：在菜单内全屏播放带声音的该集正片片段预览，支持点击画面暂停/继续、进度条跳转；按 Esc 或右上角按钮退出并停止播放。
- 菜单影像：播放该集原盘菜单动态影像。注：第 08 章《终章》原盘无独立菜单影像，对应按钮显示为「SP 菜单影像」，播放特别碟 SP 菜单影像。
- 底部导航：
  全片播放：已选光盘时播放该集；未选光盘时本盘正片依次连播（连播时自动按所选简/繁加载外挂字幕）。
  分段播放：按片长分为六段，自动定位当前选中光盘，可从任意段落直接起播。
  设定：切换「简体字幕 / 繁日字幕」与「菜单音乐」开关，立即生效并记忆。
  特别收录：特别影像（附赠粘土短片、BD2 另含 Remix / 特典映像 / SP 菜单影像）、各集正片预览与菜单影像、71 张原画扫图画廊。
- 主页背景相互切换：点击右上角「背景：剪辑PV / 背景：原生片头」按钮（或按键盘 B 键），可在「正片 PV 剪辑背景」与
  「原盘原生黑白胶片片头背景」（本盘各集原版菜单影像轮播）之间随时切换，选择会被记忆。
- 键盘快捷键：左右方向键切换光盘（未选中时按右方向键从第一章开始，左方向键从最后一章开始），数字键 1-{len(spec['eps'])} 直接选集，B 切换主页背景，Esc 返回光盘阵列/关闭弹窗。
- 播放器操作：鼠标移到底部会出现 uosc 进度条（支持拖动定位、缩略图预览、暂停、上下集、音量、全屏等按钮），
  在画面上点击鼠标右键可打开菜单切换滤镜/着色器/字幕轨/音轨；键盘 ←/→ 快退/快进 15 秒（Shift+←/→ 60 秒），
  空格暂停/继续，F 切换全屏/窗口；按 Esc、Q 或关闭播放器窗口即可退出并自动回到海报墙。
- 菜单背景音乐：打开菜单自动循环播放默认菜单配乐；点击某集光盘后自动切换为该集专属菜单原声
  （EP01–07 取自原盘各自菜单影像原声并做响度均衡放大；EP08 原盘无独立菜单影像，按盘内规则对应 SP 菜单原声），
  返回光盘阵列恢复默认曲。页面右上角显示当前曲名，并配有「音量」滑块（0–100%）可随时调节，自动记忆。
  点击播放正片的瞬间立即暂停所有菜单音乐（后台不会再响），关闭播放器后自动恢复当前页面的配乐。
- 字幕说明：正片 EP01–08 与 Remix 配有简/繁外挂 ASS 字幕；Tokuten 特典映像、SP 及各集菜单影像为原盘无对白字幕素材。

【分盘说明】
BD1：第 01–05 章（俯瞰风景 / 杀人考察前 / 痛觉残留 / 伽蓝之洞 / 矛盾螺旋）。
BD2：第 06–08 章（忘却录音 / 杀人考察后 / 终章）+ Remix + 特典映像 + SP 菜单影像。
本盘为 UDF 2.50 数据光盘，不是 DVD-Video 标准影视光盘；电视自带播放器若不支持 HTML 菜单，
可在电视/盒子上用文件管理器或支持 SMB 的播放器直接打开 videos 目录播放 MKV。
"""
    (sdir / "光盘使用说明.txt").write_text(readme, encoding="utf-8-sig")

    # clean file manifest per disc
    with open(sdir / "文件清单.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["path", "size_bytes", "category"])
        for p in sorted(sdir.rglob("*")):
            if p.is_file() and p.name != "文件清单.csv":
                rel = p.relative_to(sdir).as_posix()
                cat = rel.split("/")[0] if "/" in rel else "root"
                w.writerow([rel, p.stat().st_size, cat])

    # verify every local item video exists
    for it in items:
        assert (sdir / it["video"]).exists(), f"missing video {it['video']}"
        stem = (sdir / it["video"]).with_suffix("")
        assert Path(str(stem) + ".zh-CN.ass").exists(), f"missing zh-CN ass for {it['id']}"
        assert Path(str(stem) + ".zh-TW.ass").exists(), f"missing zh-TW ass for {it['id']}"

    total = sum(p.stat().st_size for p in sdir.rglob("*") if p.is_file())
    # note: hardlinks within staging only exist once in our link mapping
    print(tag, "logical size GiB:", round(total / 1024**3, 3), "items:", len(items), "gallery:", len(gallery_items), flush=True)

# root combined manifest
try:
    with open(stage_root / "文件清单.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["disc", "path", "size_bytes"])
        for tag in ("BD1", "BD2"):
            with open(stage_root / tag / "文件清单.csv", encoding="utf-8-sig") as rf:
                r = csv.DictReader(rf)
                for row in r:
                    w.writerow([tag, row["path"], row["size_bytes"]])
except PermissionError as e:
    print("WARN root manifest locked, skipped:", e, flush=True)
print("DONE", flush=True)
