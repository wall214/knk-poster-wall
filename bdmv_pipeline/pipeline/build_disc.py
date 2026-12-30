from pathlib import Path
import sys, os, json, time

ROOT = Path(r"F:\空之境界_BDMV主机版")
MEDIA = ROOT / "media"
SUBS = ROOT / "subs"
AG = ROOT / "assets_gen"
OBA_SRC = Path(r"F:\空之境界_BDMV主机版\_tools\OpenBDAuth-src\OpenBDAuth-main")

sys.path.insert(0, str(OBA_SRC))
os.chdir(str(OBA_SRC))

from core.disc_model import (
    Chapter, Track, MenuButton, STYLE_SHAPE,
    BUTTON_NAV, BUTTON_CHAPTER, BUTTON_SUBTITLE, SUBTITLE_OFF,
)
from core.disc_edit import starter_project, add_film, add_menu, add_button
from core.disc_adapter import build_export_plan
from modules.disc_export import export_disc
from modules.bdsim.disc import load_disc
from modules.bdsim.explore import explore, format_report
from modules.bdsim.player import Player, STATE_FILM, STATE_MENU
from modules.bdsim.hdmv import PSR_PG_STREAM, PSR_MENU_PAGE

EP_INFO = {
    1: ("俯瞰风景", "50分09秒", 3009.05),
    2: ("杀人考察（前）", "60分01秒", 3601.64),
    3: ("痛觉残留", "57分24秒", 3444.49),
    4: ("伽蓝之洞", "45分21秒", 2721.76),
    5: ("矛盾螺旋", "113分54秒", 6833.83),
    6: ("忘却录音", "59分03秒", 3543.58),
    7: ("杀人考察（后）", "120分00秒", 7200.19),
    8: ("终章", "33分04秒", 1984.32),
}
DUR_SEC = {k: v[2] for k, v in EP_INFO.items()}

# Bonus (特别收录) film titles (Manner shorts + native menu intros + SP menu)
BONUS_NAMES = {f"MENU{n:02d}": f"原版片头 · {EP_INFO[n][0]}" for n in range(1, 8)}
BONUS_NAMES["SPMENU"] = "SP 菜单动态影像 · Special Disc"
BONUS_NAMES.update({f"MANNER{n:02d}": f"附赠短片 · 剧场礼仪 {n:02d}" for n in range(1, 8)})
BD1_BONUS_FILMS = [f"MENU{n:02d}" for n in range(1, 6)] + [f"MANNER{n:02d}" for n in range(1, 6)]
BD2_BONUS_FILMS = ["SPMENU", "MANNER06", "MANNER07", "MENU06", "MENU07"]

# ================= Menu FX: 选中放大弹出 + 详情页 PV 动态背景 =================
MENU_FX = os.environ.get("KNK_MENU_FX", "1") == "1"
DISC_JPG_DIR = Path(r"F:\BD海报墙_空之境界\_shared_media\discs_jpg")
DISC_FX_LAYOUT = {}


def _disc_rgba(ep: int, size: int):
    from PIL import Image, ImageDraw
    im = Image.open(DISC_JPG_DIR / f"EP{ep:02d}.jpg").convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), fill=255)
    im.putalpha(mask)
    return im


def _register_disc_fx(main_key: str, n_discs: int, buttons):
    dsize = 244 if n_discs == 5 else 290
    ty = 350 if n_discs == 5 else 326
    off = 30
    W = dsize + 60
    H = (ty + dsize + 96 + 8) - (ty - off)
    for b in buttons:
        bid = b["id"]
        if bid.startswith(f"{main_key}_disc_"):
            ep = int(bid.split("_disc_")[1])
            cx = b["position"][0] + b["size"][0] // 2
            DISC_FX_LAYOUT[bid] = dict(ep=ep, W=W, H=H, x=cx - W // 2, y=ty - off,
                                       dsize=dsize, cy_canvas=off + dsize // 2 - 8,
                                       y_line_local=(ty + dsize + 96) - (ty - off))


def _fx_disc_button_image(bid: str, w: int, h: int, state: str):
    from PIL import Image, ImageDraw
    L = DISC_FX_LAYOUT[bid]
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    yl = L["y_line_local"]
    lx = (w - 176) // 2
    if state == "normal":
        d.rectangle([lx, yl, lx + 175, yl + 5], fill=(203, 179, 138, 46))
        return img
    disc_sz = L["dsize"] + (20 if state == "selected" else 26)
    cx, cy = w // 2, L["cy_canvas"]
    disc = _disc_rgba(L["ep"], disc_sz)
    img.alpha_composite(disc, (cx - disc_sz // 2, cy - disc_sz // 2))
    r_out = L["dsize"] // 2 + (20 if state == "selected" else 23)
    gold = (227, 196, 128, 255) if state == "selected" else (255, 228, 150, 255)
    d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], outline=gold, width=3)
    r_in = r_out - 6
    d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=(227, 75, 67, 230), width=2)
    d.rectangle([lx, yl, lx + 175, yl + 5], fill=(227, 75, 67, 255))
    return _fit_ods_budget(img)


def _fit_ods_budget(img):
    """把按钮图形压缩颜色并确保 IGS ODS RLE 段小于 BD-ROM 65535 字节上限。"""
    from PIL import Image
    from modules.igs.palette import PaletteBuilder
    from modules.igs.rle import encode_rle
    src_rgb = img.convert("RGB")
    src_a = img.getchannel("A")
    a_map = src_a.point(lambda v: 0 if v < 24 else (96 if v < 170 else 255))
    for colors in (64, 48, 40, 32, 24, 18, 14):
        q = src_rgb.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert("RGBA")
        q.putalpha(a_map)
        pb = PaletteBuilder(palette_id=0)
        pb.quantize_image(q)
        idx, w2, h2 = pb.quantize_image(q)
        rle_len = len(encode_rle(idx, w2, h2))
        if rle_len + 11 < 54000:
            return q
    return q


def _install_button_fx_hook():
    if not MENU_FX:
        return
    import modules.menu_author as _ma
    orig_fn = _ma.button_state_image

    def patched(spec, width, height, state):
        txt = getattr(spec, "text", "") or ""
        if txt in DISC_FX_LAYOUT and width >= DISC_FX_LAYOUT[txt]["W"] - 4:
            return _fx_disc_button_image(txt, width, height, state)
        return orig_fn(spec, width, height, state)

    _ma.button_state_image = patched


def fmt_mark(sec: float) -> str:
    s = int(round(sec))
    h, r = divmod(s, 3600)
    m, ss = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{ss:02d}.000"


def build_and_export(disc: str, out_name: str = None):
    is_bd1 = disc.lower() == "bd1"
    disc_no = 1 if is_bd1 else 2
    eps = [1, 2, 3, 4, 5] if is_bd1 else [6, 7, 8]
    spec_all = json.loads((ROOT / "menu_art_spec.json").read_text(encoding="utf-8"))

    if is_bd1:
        page_keys = ["main_bd1"] + [f"{p}_EP{ep:02d}" for ep in eps for p in ("detail", "seg")] + ["extras_menu", "extras_menu_2"]
        main_key = "main_bd1"
        film_keys = [f"EP{ep:02d}" for ep in eps] + BD1_BONUS_FILMS
    else:
        page_keys = ["main_bd2"] + [f"{p}_EP{ep:02d}" for ep in eps for p in ("detail", "seg")] + ["extras_bd2_1", "extras_bd2_2"]
        main_key = "main_bd2"
        film_keys = [f"EP{ep:02d}" for ep in eps] + ["REMIX", "TOKUTEN"] + BD2_BONUS_FILMS

    # Verify inputs ready
    missing = []
    for fk in film_keys:
        for ext in (".264", ".ac3"):
            p = MEDIA / f"{fk}{ext}"
            if not p.exists() or p.stat().st_size < 100_000:
                missing.append(str(p))
    for pk in page_keys:
        if pk not in spec_all:
            missing.append("menu art " + pk)
    # Subtitles check (JP optional if extraction missing, but expect present)
    for fk in film_keys:
        if fk.startswith("EP"):
            for suf in ("_sc.sup", "_tc.sup"):
                p = SUBS / f"{fk}{suf}"
                if not p.exists() or p.stat().st_size < 10_000:
                    missing.append(str(p))
        else:
            if fk == "REMIX":
                for suf in ("_sc.sup", "_tc.sup"):
                    p = SUBS / f"{fk}{suf}"
                    if not p.exists() or p.stat().st_size < 10_000:
                        missing.append(str(p))
    if missing:
        raise RuntimeError("Missing required assets: " + "; ".join(missing[:15]))

    # Compute expected disc size to choose bd25 vs bd50
    es_bytes = 0
    for fk in film_keys:
        es_bytes += (MEDIA / f"{fk}.264").stat().st_size + (MEDIA / f"{fk}.ac3").stat().st_size
    # TS muxing overhead ~7%, subtitles & menus extra
    ts_est = es_bytes * 1.075 + 2_500_000_000
    disc_size = "bd25" if ts_est < 23_200_000_000 else "bd50"
    print(f"[{disc.upper()}] Elementary sum={es_bytes/1e9:.2f} GB, estimated disc ~{ts_est/1e9:.2f} GB -> target {disc_size}", flush=True)

    out_dir = ROOT / (out_name or f"{disc.upper()}_OUT")
    out_dir.mkdir(parents=True, exist_ok=True)
    project_name = "KNK_BD1_MOVIE" if is_bd1 else "KNK_BD2_MOVIE"
    disc_title = "空之境界 第01-05章 BD1" if is_bd1 else "空之境界 第06-08章 BD2"

    g = starter_project()
    g.settings.app_lang = "en"
    g.settings.project_name = project_name
    g.settings.disc_title = disc_title
    g.settings.export_format = "iso"
    g.settings.clean_iso_temp = False  # keep BDMV folder + ISO side-by-side
    g.settings.output_path = str(out_dir)
    g.settings.disc_size = disc_size
    g.settings.disc_title_meta = True

    # Create menus for every page key (main uses existing main_menu)
    menu_id_map = {}
    main_m = g.main_menu
    menu_id_map[main_key] = main_m.id
    extra_menu_names = {f"detail_EP{ep:02d}": f"{EP_INFO[ep][0]} 详情" for ep in eps}
    for ep in eps:
        extra_menu_names[f"seg_EP{ep:02d}"] = f"{EP_INFO[ep][0]} 分段"
    if is_bd1:
        extra_menu_names["extras_menu"] = "特别收录 1"
        extra_menu_names["extras_menu_2"] = "特别收录 2"
    else:
        extra_menu_names["extras_bd2_1"] = "特别收录 1"
        extra_menu_names["extras_bd2_2"] = "特别收录 2"

    for idx, pk in enumerate(page_keys):
        if pk == main_key:
            continue
        m = add_menu(g, extra_menu_names.get(pk, pk), (1200.0 + (idx % 4) * 520.0, 200.0 + (idx // 4) * 380.0), menu_id=None)
        menu_id_map[pk] = m.id

    # Create film nodes for film_keys
    film_id_map = {}
    for idx, fk in enumerate(film_keys):
        if idx == 0:
            f = g.films[0]
        else:
            f = add_film(g, fk, (600.0, 300.0 + idx * 260.0))
        if fk.startswith("EP"):
            f.name = f"{int(fk[2:]):02d} {EP_INFO[int(fk[2:])][0]}"
        elif fk in BONUS_NAMES:
            f.name = BONUS_NAMES[fk]
        else:
            f.name = fk
        f.video_base = str(MEDIA / f"{fk}.264")
        f.fps = 23.976
        f.audio_tracks = [Track(id="a_jpn", path=str(MEDIA / f"{fk}.ac3"), lang="jpn")]
        f.start_audio = "a_jpn"
        sub_tracks = []
        if fk.startswith("EP") or fk == "REMIX":
            p_sc = SUBS / f"{fk}_sc.sup"
            p_tc = SUBS / f"{fk}_tc.sup"
            if p_sc.exists():
                sub_tracks.append(Track(id="s_sc", path=str(p_sc), lang="chi"))
            if p_tc.exists():
                sub_tracks.append(Track(id="s_tc", path=str(p_tc), lang="zho"))
        p_jp = AG / f"{fk}_jpn.sup"
        if p_jp.exists():
            sub_tracks.append(Track(id="s_jp", path=str(p_jp), lang="jpn"))
        f.subtitle_tracks = sub_tracks
        if any(t.id == "s_sc" for t in sub_tracks):
            f.start_subtitle = "s_sc"
        # chapters for main episodes: 6 segments
        if fk.startswith("EP"):
            dur = DUR_SEC[int(fk[2:])]
            chs = []
            for s in range(6):
                st = dur * s // 6
                chs.append(Chapter(id=f"seg{s+1}", time=fmt_mark(st)))
            f.chapters = chs
        else:
            f.chapters = [Chapter(id="c1", time="00:00:00.000")]
        f.end_target = menu_id_map[main_key]
        film_id_map[fk] = f.id

    # Register FX layout & install button image hook before export plan
    if MENU_FX:
        _register_disc_fx(main_key, len(eps), spec_all[main_key]["buttons"])
        _install_button_fx_hook()

    # Configure menu pages & buttons from menu_art_spec
    for pk in page_keys:
        page_spec = spec_all[pk]
        m = g.menu(menu_id_map[pk])
        m.buttons = []
        # background & dedicated BGM loop
        m.background.image = page_spec["image"]
        bgv = AG / "menu_bg" / f"{pk}.264"
        m.background.video = str(bgv) if (MENU_FX and bgv.exists()) else None
        m.background.duration = 30.0
        if pk.startswith("detail_EP") or pk.startswith("seg_EP"):
            epn = int(pk.split("EP")[1][:2])
            m.background.audio = str(AG / f"bgm_EP{epn:02d}_loop.ac3")
        else:
            # Main page & extras pages use the native SP theme menu track (NOT EP01 chapter music)
            m.background.audio = str(AG / "bgm_main_sp_loop.ac3")

        m.button_style.kind = STYLE_SHAPE
        m.button_style.shape = "line"
        m.button_style.color_normal = "#CBB38A"
        m.button_style.opacity_normal = 18
        m.button_style.color_selected = "#E34B43"
        m.button_style.opacity_selected = 100
        m.button_style.color_activated = "#FFD700"
        m.button_style.opacity_activated = 100

        for b in page_spec["buttons"]:
            kind_str = b["kind"]
            if kind_str == "nav":
                k = BUTTON_NAV
            elif kind_str == "chapter":
                k = BUTTON_CHAPTER
            elif kind_str == "subtitle":
                k = BUTTON_SUBTITLE
            else:
                raise ValueError("unknown kind " + kind_str)

            target = None
            fid = None
            cref = b.get("content_ref")
            if k == BUTTON_NAV:
                t = b.get("target")
                if t == "MAIN":
                    target = menu_id_map[main_key]
                elif t and t.startswith("FILM:"):
                    target = film_id_map[t.split(":", 1)[1]]
                else:
                    # target page key: main page keys map directly; detail_EPxx / seg_EPxx exist
                    target = menu_id_map.get(t, t)
            elif k in (BUTTON_CHAPTER, BUTTON_SUBTITLE):
                fk = b.get("film_key")
                if not fk and cref and cref.startswith("seg"):
                    # segment art spec included film_key
                    pass
                fid = film_id_map[fk] if fk else None
                if k == BUTTON_SUBTITLE and cref == "OFF":
                    cref = SUBTITLE_OFF

            pos, sz = b["position"], b["size"]
            if MENU_FX and b["id"] in DISC_FX_LAYOUT:
                L = DISC_FX_LAYOUT[b["id"]]
                pos, sz = [L["x"], L["y"]], [L["W"], L["H"]]
            mb = MenuButton(
                id=b["id"], kind=k, label=b["id"], target=target, film_id=fid, content_ref=cref,
                position=pos, size=sz, dpad=b.get("dpad") or {},
            )
            add_button(m, mb)
        m.default_button_id = m.buttons[0].id if m.buttons else None
        m.default_film_id = film_id_map[f"EP{eps[0]:02d}"]

    g.start_target = menu_id_map[main_key]
    # check for unreachable / preflight via build_export_plan
    t0 = time.time()
    plan = build_export_plan(g)
    if getattr(plan, "unreachable", None):
        print(f"[{disc.upper()}] WARNING unreachable menus:", plan.unreachable, flush=True)
    # Save graph snapshot for inspection/debug
    (out_dir / "project_graph_summary.json").write_text(json.dumps({
        "disc_size": disc_size, "title": disc_title, "films": [f.name for f in g.films],
        "menu_pages": len(g.menus), "est_gb": round(ts_est / 1e9, 2),
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[{disc.upper()}] Exporting disc (tsMuxeR mux + HDMV menus + UDF 2.50 ISO)...", flush=True)
    ready = []
    ok, msg = export_disc(plan.project_state, lambda s: print(f"[export {disc}] {s}", flush=True),
                          lambda p: None, plan.pages_specs, on_disc_ready=ready.append)
    print(f"[{disc.upper()}] export ok={ok} msg={msg} elapsed={round((time.time()-t0)/60, 2)} min", flush=True)
    if not ok:
        raise RuntimeError(f"export failed: {msg}")

    # 1. Simulator full exploration on exported BDMV folder
    print(f"[{disc.upper()}] Running bdsim explore on BDMV folder...", flush=True)
    d = load_disc(str(out_dir))
    rep = explore(d, tv_3d=False, max_states=200000)
    report_txt = format_report(d, [rep])
    (out_dir / "simulate_report.txt").write_text(report_txt, encoding="utf-8")
    print(report_txt[-1500:], flush=True)
    if not rep.ok:
        raise RuntimeError(f"Simulator found errors/warnings for {disc}: see simulate_report.txt")

    # 2. Realistic remote-button scenario assertions via Player
    main_node = g.main_menu
    # map positions for testing from art spec
    main_pos = {b["id"]: tuple(b["position"]) for b in spec_all[main_key]["buttons"]}
    detail_pos = {b["id"]: tuple(b["position"]) for b in spec_all[f"detail_EP{eps[0]:02d}"]["buttons"]}
    seg_pos = {b["id"]: tuple(b["position"]) for b in spec_all[f"seg_EP{eps[0]:02d}"]["buttons"]}

    def find_button_id(player, page_obj, x, y):
        for b in page_obj.buttons():
            if b.x == x and b.y == y:
                return b.button_id
        raise AssertionError(f"button at ({x},{y}) not found on page {page_obj.page_id}: {[(b.button_id,b.x,b.y) for b in page_obj.buttons]}")

    # Scenario 1: insert disc -> main menu; first button default is disc 1 -> Enter opens detail menu 1
    p = Player(d)
    p.insert_disc()
    assert p.state == STATE_MENU, f"expected menu after insert, got {p.state}"
    detail1_page_id = None
    # press ok on default first button -> goes to detail of first ep
    p.press("ok")
    assert p.state == STATE_MENU, f"expected detail menu after ok on disc, got {p.state}"

    # Scenario 2: on detail page click 播放本篇 -> starts film with SC subs (PG stream 1, enabled)
    pg = p.current_page()
    bplay = find_button_id(p, pg, *detail_pos[f"detail_EP{eps[0]:02d}_act_play"])
    p.activate_button(bplay)
    assert p.state == STATE_FILM, f"expected film after clicking 播放本篇, got {p.state}"
    pg_stream = p.regs.psr[PSR_PG_STREAM]
    assert (pg_stream & 0xFFF) == 1 and (pg_stream & 0x80000000), f"expected SC subtitle track 1 ON, got {hex(pg_stream)}"
    print(f"[{disc.upper()}] Scenario 2 passed: play main ep -> film, PG_STREAM={hex(pg_stream)} (SC ON)")

    # Scenario 3: fresh player -> detail -> 分段播放 -> seg 3 -> starts film at chapter mark index 2
    p = Player(d)
    p.insert_disc()
    p.press("ok")  # into detail 1
    pg = p.current_page()
    bseg = find_button_id(p, pg, *detail_pos[f"detail_EP{eps[0]:02d}_act_seg"])
    p.activate_button(bseg)
    assert p.state == STATE_MENU, "expected segment menu"
    pg = p.current_page()
    b_s3 = find_button_id(p, pg, *seg_pos[f"seg_EP{eps[0]:02d}_s3"])
    p.activate_button(b_s3)
    assert p.state == STATE_FILM, f"expected film after segment button, got {p.state}"
    sm = getattr(p, "start_mark", None)
    print(f"[{disc.upper()}] Scenario 3 passed: segment 3 button -> film start_mark={sm}")
    assert sm == 2, f"expected start_mark 2 for 3rd segment, got {sm}"

    # Scenario 4: choose 繁中 subtitle on detail page then click 播放本篇 -> PG track 2
    p = Player(d)
    p.insert_disc()
    p.press("ok")
    pg = p.current_page()
    b_tc = find_button_id(p, pg, *detail_pos[f"detail_EP{eps[0]:02d}_sub_tc"])
    p.activate_button(b_tc)
    bplay = find_button_id(p, p.current_page(), *detail_pos[f"detail_EP{eps[0]:02d}_act_play"])
    p.activate_button(bplay)
    assert p.state == STATE_FILM, "expected film after subtitle TC + play"
    pg_stream = p.regs.psr[PSR_PG_STREAM]
    assert (pg_stream & 0xFFF) == 2 and (pg_stream & 0x80000000), f"expected TC track 2 ON, got {hex(pg_stream)}"
    print(f"[{disc.upper()}] Scenario 4 passed: subtitle TC selection -> PG_STREAM={hex(pg_stream)}")

    # Scenario 5: choose 关闭 subtitle then play -> subtitles OFF
    p = Player(d)
    p.insert_disc()
    p.press("ok")
    pg = p.current_page()
    b_off = find_button_id(p, pg, *detail_pos[f"detail_EP{eps[0]:02d}_sub_off"])
    p.activate_button(b_off)
    bplay = find_button_id(p, p.current_page(), *detail_pos[f"detail_EP{eps[0]:02d}_act_play"])
    p.activate_button(bplay)
    pg_stream = p.regs.psr[PSR_PG_STREAM]
    assert not (pg_stream & 0x80000000), f"expected subtitles OFF, got {hex(pg_stream)}"
    print(f"[{disc.upper()}] Scenario 5 passed: subtitle OFF -> PG_STREAM={hex(pg_stream)}")

    # Scenario 6: main extras button -> bonus page 1 -> first bonus film plays -> end returns to main menu
    p = Player(d)
    p.insert_disc()
    main_pl_id = p.playlist_id
    ex_btn_spec = next(b for b in spec_all[main_key]["buttons"] if (b.get("target") or "").startswith("extras"))
    bex = find_button_id(p, p.current_page(), *ex_btn_spec["position"])
    p.activate_button(bex)
    assert p.state == STATE_MENU, f"expected extras menu, got {p.state}"
    ex_pk = ex_btn_spec["target"]
    first_play_b = next(b for b in spec_all[ex_pk]["buttons"] if (b.get("target") or "").startswith("FILM:"))
    bpl = find_button_id(p, p.current_page(), *first_play_b["position"])
    p.activate_button(bpl)
    assert p.state == STATE_FILM, f"expected bonus film playing, got {p.state}"
    p.playlist_end()
    assert p.state == STATE_MENU and p.playlist_id == main_pl_id, f"expected return to main menu PL {main_pl_id}, got state={p.state} pl={p.playlist_id}"
    print(f"[{disc.upper()}] Scenario 6 passed: bonus entry -> {first_play_b['target']} plays and end returns to main menu PL {p.playlist_id}")

    iso_path = out_dir / f"{project_name}.iso"
    assert iso_path.exists() and iso_path.stat().st_size > 50_000_000, f"ISO missing or too small: {iso_path}"
    bdmv_path = out_dir / "BDMV"
    assert bdmv_path.exists(), f"BDMV folder missing"
    summary = {
        "disc": disc.upper(), "ok": True, "disc_size_class": disc_size,
        "iso_path": str(iso_path), "iso_bytes": iso_path.stat().st_size, "iso_gb": round(iso_path.stat().st_size / 1e9, 3),
        "bdmv_path": str(bdmv_path), "simulator_ok": True,
        "scenarios_passed": ["insert_menu", "play_ep_sc_sub", "segment3_jump", "tc_sub_switch", "sub_off", "bonus_play_and_return_main"],
    }
    (out_dir / "build_result.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{disc.upper()}] ALL BDMV BUILD & VERIFICATION PASSED: ISO={summary['iso_gb']} GB", flush=True)
    return summary


if __name__ == "__main__":
    which = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    if which in ("bd1", "all"):
        build_and_export("bd1")
    if which in ("bd2", "all"):
        build_and_export("bd2")
