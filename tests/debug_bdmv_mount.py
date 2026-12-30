# -*- coding: utf-8 -*-
"""BDMV 主机版挂载盘只读验证：bdsim explore + 5 组遥控器场景 + ffprobe 流规格"""
import os, sys, json, subprocess

ROOT = r'F:\空之境界_BDMV主机版'
OBA = os.path.join(ROOT, '_tools', 'OpenBDAuth-src', 'OpenBDAuth-main')
sys.path.insert(0, OBA)
os.chdir(OBA)

from modules.bdsim.disc import load_disc
from modules.bdsim.explore import explore, format_report
from modules.bdsim.player import Player, STATE_FILM, STATE_MENU
from modules.bdsim.hdmv import PSR_PG_STREAM

spec_all = json.load(open(os.path.join(ROOT, 'menu_art_spec.json'), encoding='utf-8'))
FFPROBE = r'F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffprobe.exe'

def find_button_id(player, page_obj, x, y):
    for b in page_obj.buttons():
        if b.x == x and b.y == y:
            return b.button_id
    raise AssertionError(f'button at ({x},{y}) not found on page {page_obj.page_id}')

def chk(name, ok, extra=''):
    print(('[PASS] ' if ok else '[FAIL] ') + name + ((' | ' + extra) if extra else ''))
    return bool(ok)

def verify(tag, mnt, eps):
    root = mnt + '\\'
    print(f'\n=== {tag} MOUNTED ISO ({mnt}) ===')
    fails = 0
    d = load_disc(root)
    rep = explore(d, tv_3d=False)
    txt = format_report(d, [rep])
    fails += not chk(f'{tag} bdsim explore ok', rep.ok, txt.strip().splitlines()[-1][:160] if txt.strip() else '')
    main_key = 'main_bd1' if tag == 'BD1' else 'main_bd2'
    main_pos = {b['id']: tuple(b['position']) for b in spec_all[main_key]['buttons']}
    ep0 = eps[0]
    detail_pos = {b['id']: tuple(b['position']) for b in spec_all[f'detail_EP{ep0:02d}']['buttons']}
    seg_pos = {b['id']: tuple(b['position']) for b in spec_all[f'seg_EP{ep0:02d}']['buttons']}

    # 1 insert_menu
    p = Player(d); p.insert_disc()
    fails += not chk(f'{tag} S1 insert_menu', p.state == STATE_MENU)
    p.press('ok')
    fails += not chk(f'{tag} S1 main->detail', p.state == STATE_MENU and p.current_page() is not None)

    # 2 play main ep with SC subs
    bplay = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_act_play'])
    p.activate_button(bplay)
    pg = p.regs.psr[PSR_PG_STREAM]
    fails += not chk(f'{tag} S2 play_ep_sc_sub', p.state == STATE_FILM and (pg & 0xFFF) == 1 and bool(pg & 0x80000000), hex(pg))

    # 3 segment 3 jump
    p = Player(d); p.insert_disc(); p.press('ok')
    bseg = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_act_seg'])
    p.activate_button(bseg)
    b_s3 = find_button_id(p, p.current_page(), *seg_pos[f'seg_EP{ep0:02d}_s3'])
    p.activate_button(b_s3)
    sm = getattr(p, 'start_mark', None)
    fails += not chk(f'{tag} S3 segment3_jump', p.state == STATE_FILM and sm == 2, f'start_mark={sm}')

    # 4 TC sub switch
    p = Player(d); p.insert_disc(); p.press('ok')
    btc = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_sub_tc'])
    p.activate_button(btc)
    bplay = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_act_play'])
    p.activate_button(bplay)
    pg = p.regs.psr[PSR_PG_STREAM]
    fails += not chk(f'{tag} S4 tc_sub_switch', p.state == STATE_FILM and (pg & 0xFFF) == 2 and bool(pg & 0x80000000), hex(pg))

    # 5 sub off
    p = Player(d); p.insert_disc(); p.press('ok')
    boff = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_sub_off'])
    p.activate_button(boff)
    bplay = find_button_id(p, p.current_page(), *detail_pos[f'detail_EP{ep0:02d}_act_play'])
    p.activate_button(bplay)
    pg = p.regs.psr[PSR_PG_STREAM]
    fails += not chk(f'{tag} S5 sub_off', p.state == STATE_FILM and not (pg & 0x80000000), hex(pg))

    # ffprobe on a large movie m2ts
    stream_dir = os.path.join(root, 'BDMV', 'STREAM')
    big = max((os.path.join(stream_dir, f) for f in os.listdir(stream_dir) if f.endswith('.m2ts')), key=os.path.getsize)
    out = subprocess.check_output([FFPROBE, '-v', 'error', '-show_entries',
        'stream=index,codec_type,codec_name,width,height,r_frame_rate,channels,sample_rate',
        '-of', 'json', big], text=True, encoding='utf-8', errors='replace')
    streams = json.loads(out)['streams']
    v = [s for s in streams if s['codec_type'] == 'video']
    a = [s for s in streams if s['codec_type'] == 'audio']
    s = [s for s in streams if s['codec_type'] == 'subtitle']
    ok = (len(v) == 1 and v[0]['codec_name'] == 'h264' and v[0]['width'] == 1920 and v[0]['height'] == 1080
          and len(a) >= 1 and all(x['codec_name'] == 'ac3' for x in a)
          and len(s) >= 3 and all(x['codec_name'] in ('pg', 'pgs', 'hdmv_pgs_subtitle') for x in s))
    fails += not chk(f'{tag} ffprobe 主片规格', ok,
        f'{os.path.basename(big)} {os.path.getsize(big)//1048576}MB | V={len(v)} A={len(a)} S={len(s)} | '
        f'{v[0]["codec_name"] if v else "?"} {v[0]["width"] if v else "?"}x{v[0]["height"] if v else "?"} '
        f'{v[0]["r_frame_rate"] if v else "?"} / {",".join(x["codec_name"]+str(x.get("channels","")) for x in a)}')
    return fails

if __name__ == '__main__':
    f = 0
    f += verify('BD1', 'H:', [1, 2, 3, 4, 5])
    f += verify('BD2', 'I:', [6, 7, 8])
    print('\n=== BDMV MOUNT VERIFY FAILS =', f, '===')
    sys.exit(0 if f == 0 else 1)
