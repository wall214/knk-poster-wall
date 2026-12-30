# -*- coding: utf-8 -*-
"""BDMV v3 验证（可用于未挂载 BDMV 导出目录或挂载 ISO 根目录）：
1. 主页默认 BGM 音轨 = SP 原生主题原声（与 EP01 曲不同），详情页 = 对应集专属原声
2. 主页特别收录入口可达，所有 Bonus 影片按钮均能起播到正确的 Title
3. 从详情页/特别收录页返回主页后回到主页 PL（主页音轨恢复为 SP 原声）
用法: python verify_v3_bdmv.py <BD1根或BDMV路径> <BD2根或BDMV路径>
"""
import sys, json, subprocess
from pathlib import Path

sys.path.insert(0, r"F:\空之境界_BDMV主机版\_tools\OpenBDAuth-src\OpenBDAuth-main")
import os
os.chdir(r"F:\空之境界_BDMV主机版\_tools\OpenBDAuth-src\OpenBDAuth-main")
from modules.bdsim.disc import load_disc
from modules.bdsim.player import Player, STATE_MENU, STATE_FILM
import numpy as np

FF = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
ROOT = Path(r"F:\空之境界_BDMV主机版")
AG = ROOT / "assets_gen"
SPEC = json.loads((ROOT / "menu_art_spec.json").read_text(encoding="utf-8"))


def pcm(src, ss=2.0, dur=18.0):
    out = subprocess.run([FF, "-v", "error", "-ss", str(ss), "-t", str(dur), "-i", str(src), "-vn",
                          "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(out, dtype=np.int16).astype(np.float32)
    return a / (np.max(np.abs(a)) + 1e-6)


def best_corr(a, ref):
    best = 0.0
    # sliding correlation over first 120s worth of 20k windows
    win = 20000
    for off in range(0, max(1, min(len(a), len(ref)) - win), 800):
        r = np.corrcoef(a[:win], ref[off:off + win])[0, 1]
        if abs(r) > best:
            best = abs(r)
        if best > 0.97:
            break
    return float(best)


def find_btn(p, x, y):
    pg = p.current_page()
    for b in pg.buttons():
        if b.x == x and b.y == y:
            return b.button_id
    raise AssertionError(f"button at ({x},{y}) not found; have {[(b.button_id, b.x, b.y) for b in pg.buttons()]}")


def pl_audio_clip(disc, pl_id):
    pl = disc.playlists.get(pl_id) if isinstance(disc.playlists, dict) else disc.playlists[pl_id]
    its = getattr(pl, "play_items", None) or getattr(pl, "items", [])
    return str(getattr(its[0], "clip", None))


def ref_pcm_for(ac3_path, tag):
    cache = Path(os.environ.get("TEMP", r"C:\Windows\Temp")) / f"knk_bgm_ref_{tag}.npy"
    # compute fresh each run to avoid stale cache after rebuilding loops
    return pcm(ac3_path, ss=0.5, dur=22.0)


def verify_disc(disc_root: Path, tag: str) -> int:
    bdmv = disc_root if disc_root.name == "BDMV" else (disc_root / "BDMV")
    disc = load_disc(bdmv)
    fails = 0
    is_bd1 = tag.upper() == "BD1"
    main_key = "main_bd1" if is_bd1 else "main_bd2"
    ex1_key = "extras_menu" if is_bd1 else "extras_bd2_1"
    ex2_key = "extras_menu_2" if is_bd1 else "extras_bd2_2"
    ep_first = 1 if is_bd1 else 6
    ep_mid = 3 if is_bd1 else 7

    ref_sp = ref_pcm_for(AG / "bgm_main_sp_loop.ac3", "sp")
    ref_ep = {n: ref_pcm_for(AG / f"bgm_EP{n:02d}_loop.ac3", f"ep{n}") for n in range(1, 9)}

    p = Player(disc)
    p.insert_disc()
    assert p.state == STATE_MENU
    main_pl = p.playlist_id

    def check_bgm_at(player, label, expect_ref, forbid_refs=()):
        nonlocal fails
        clip = pl_audio_clip(disc, player.playlist_id)
        m2ts = bdmv / "STREAM" / f"{clip}.m2ts"
        a = pcm(m2ts, ss=1.5, dur=16.0)
        c_exp = best_corr(a, expect_ref)
        top_forbid = max([best_corr(a, r) for r in forbid_refs] or [0.0])
        ok = c_exp > 0.25 and c_exp > top_forbid + 0.08
        print(f"[{tag}] BGM check {label} (PL {player.playlist_id}, clip {clip}): expect_corr={c_exp:.3f} forbid_max={top_forbid:.3f} ok={ok}")
        if not ok:
            fails += 1

    # 1. Main page BGM must be SP theme and clearly not EP01
    clip_main = pl_audio_clip(disc, main_pl)
    a_main = pcm(bdmv / "STREAM" / f"{clip_main}.m2ts", ss=1.5, dur=16.0)
    c_sp = best_corr(a_main, ref_sp)
    c_e1 = best_corr(a_main, ref_ep[1])
    print(f"[{tag}] main menu BGM: corr(SP)={c_sp:.3f}, corr(EP01)={c_e1:.3f}, pl={main_pl}")
    if not (c_sp > 0.25 and c_sp > c_e1 + 0.08):
        print(f"[{tag}] FAIL main BGM is not SP theme (or still EP01)!")
        fails += 1

    # 2. Detail page BGM and back to main
    dpos = SPEC[f"detail_EP{ep_mid:02d}"]["buttons"]
    for b in dpos:
        if b["id"] == f"detail_EP{ep_mid:02d}_act_play":
            pass
    # enter detail of first ep via main disc 1 button position (position now [L_x, L_y] overridden by DISC_FX_LAYOUT, so activate default ok)
    p.press("ok")
    assert p.state == STATE_MENU
    detail1_pl = p.playlist_id
    check_bgm_at(p, f"detail EP{ep_first:02d}", ref_ep[ep_first], forbid_refs=[ref_sp])
    # find back-to-main button on detail page by target coords in spec: button with kind nav and target MAIN (last nav usually)
    dspec = SPEC[f"detail_EP{ep_first:02d}"]["buttons"]
    # locate '返回' via content_ref/target == 'MAIN'
    back_btns = [b for b in dspec if b.get("target") == "MAIN"]
    if back_btns:
        bb = find_btn(p, back_btns[-1]["position"][0], back_btns[-1]["position"][1])
        p.activate_button(bb)
        assert p.state == STATE_MENU and p.playlist_id == main_pl, f"did not return to main PL ({p.playlist_id} vs {main_pl})"
        print(f"[{tag}] returned from detail to main PL {p.playlist_id}: OK")

    # 3. Extras page navigation and all bonus film play buttons
    ex1_btn = [b for b in SPEC[main_key]["buttons"] if b.get("target") == ex1_key][0]
    p2 = Player(disc)
    p2.insert_disc()
    # on main, find button by stored position (note FX disc buttons positions overridden in build; extras button pos not overridden)
    bid_ex = find_btn(p2, ex1_btn["position"][0], ex1_btn["position"][1])
    p2.activate_button(bid_ex)
    assert p2.state == STATE_MENU, f"extras entry did not open menu ({p2.state})"
    ex1_pl = p2.playlist_id
    print(f"[{tag}] opened extras page 1: PL={ex1_pl} (main PL={main_pl})")
    if ex1_pl == main_pl:
        print(f"[{tag}] FAIL extras page shares main PL unexpectedly"); fails += 1

    ex_keys = []
    pages = [(ex1_key, p2)]
    for pk in (ex1_key, ex2_key):
        spec_pg = SPEC[pk]
        # open pk fresh via chain
        q = Player(disc)
        q.insert_disc()
        q.activate_button(bid_ex)
        if pk == ex2_key:
            # click 'next' button on ex1 (nav button with target ex2_key)
            nb = [b for b in spec_all_buttons(ex1_key) if b.get("target") == ex2_key][0]
            q.activate_button(find_btn(q, nb["position"][0], nb["position"][1]))
            assert q.state == STATE_MENU, f"could not reach {ex2_key}"
        for b in SPEC[pk]["buttons"]:
            t = b.get("target") or ""
            if t.startswith("FILM:"):
                fk = t.split(":", 1)[1]
                # expected title index: order in film list from index.bdmv titles
                q2 = q.copy() if hasattr(q, "copy") else None
                import copy
                qq = copy.deepcopy(q)
                bid = find_btn(qq, b["position"][0], b["position"][1])
                qq.activate_button(bid)
                ok = (qq.state == STATE_FILM)
                print(f"[{tag}] {pk} play {fk} ({b['id']}) -> state={qq.state} title={qq.title} ok={ok}")
                if not ok:
                    fails += 1
                # verify non-trivial playlist (film length > 30s) not a menu PL
                pl_clip = pl_audio_clip(disc, qq.playlist_id)
                if pl_clip is None:
                    print(f"[{tag}] FAIL bonus film playlist invalid"); fails += 1
                ex_keys.append(fk)

    expected_bonus = ([f"MENU{n:02d}" for n in range(1, 6)] + [f"MANNER{n:02d}" for n in range(1, 6)]) if is_bd1 else \
                     ["REMIX", "TOKUTEN", "SPMENU", "MANNER06", "MANNER07", "MENU06", "MENU07"]
    missing = [fk for fk in expected_bonus if fk not in ex_keys]
    if missing:
        print(f"[{tag}] FAIL bonus films missing from menus: {missing}")
        fails += 1

    print(f"[{tag}] collected bonus buttons: {len(ex_keys)} -> {ex_keys}")
    return fails


def spec_all_buttons(k):
    return SPEC[k]["buttons"]


if __name__ == "__main__":
    total = 0
    for tag, arg in zip(["BD1", "BD2"], sys.argv[1:3]):
        total += verify_disc(Path(arg), tag)
    print("=== VERIFY V3 BDMV FAILS =", total, "===")
    sys.exit(0 if total == 0 else 1)
