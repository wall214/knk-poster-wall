# -*- coding: utf-8 -*-
"""PC 海报墙版只读自检（默认只查大小与结构，--full 才重算两张 ISO 的 SHA256）"""
import os, sys, hashlib

FULL = '--full' in sys.argv
PC_ROOT = r'F:\BD海报墙_空之境界'
SRC = r'C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat'
EXPECT_ISO = {
    os.path.join(PC_ROOT, '空之境界_BD1.iso'): (14664138752, 'EFF54F6D8F727CD88224EF936B2D55CDDE909B8A3B3342118268B59B91B7C472'),
    os.path.join(PC_ROOT, '空之境界_BD2.iso'): (15843852288, '130AD7D71429C538DB7C24478815AB94FF40A62BBE5ACE74AB720DBC5376306A'),
}
HOST_SHA = '092C6F7B15A2C841E135F96DFCE7730068C08FE9FC87317CD5FA32C6CE6974D8'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest().upper()

fails = 0
def chk(name, cond, extra=''):
    global fails
    print(('[PASS] ' if cond else '[FAIL] ') + name + ((' | ' + extra) if extra else ''))
    if not cond:
        fails += 1

for p, (sz, digest) in EXPECT_ISO.items():
    ok = os.path.exists(p) and os.path.getsize(p) == sz
    if ok and FULL:
        ok = sha256(p) == digest
    chk('PC ISO ' + os.path.basename(p), ok, f'{os.path.getsize(p) if os.path.exists(p) else 0} bytes')

for fn in ['MenuHost.cs', 'menu_template.html', 'deploy_final.py', 'build_native.py']:
    chk('源码 ' + fn, os.path.exists(os.path.join(SRC, fn)))
chk('menu_host.exe', sha256(os.path.join(PC_ROOT, '_tools', 'menu_host.exe')) == HOST_SHA)

for drv, eps in [('E:', range(1, 6)), ('G:', range(6, 9))]:
    tag = os.path.join(drv + os.sep, 'KNOKAI_TAG.txt')
    if not os.path.exists(tag):
        print(f'[SKIP] {drv} 未挂载（双击 ISO 挂载后可再测）')
        continue
    chk(f'{drv} menu_host.exe', sha256(os.path.join(drv + os.sep, 'menu_host.exe')) == HOST_SHA)
    html = open(os.path.join(drv + os.sep, 'index.html'), encoding='utf-8').read()
    for m in ['bgmVolSlider', 'homeVidA', 'nodownload', '返回光盘阵列']:
        chk(f'{drv} index.html 含 {m}', m in html)
    for ep in eps:
        bp = os.path.join(drv + os.sep, 'assets', 'bgm', f'EP{ep:02d}.mp3')
        chk(f'{drv} BGM EP{ep:02d}.mp3', os.path.exists(bp) and os.path.getsize(bp) > 100000)
    chk(f'{drv} 内置 mpv', os.path.exists(os.path.join(drv + os.sep, 'player', 'mpv', 'mpv.exe')))
    chk(f'{drv} uosc 目录', os.path.isdir(os.path.join(drv + os.sep, 'player', 'mpv_uosc')))

print(f'\n=== VERIFY PC FAILS = {fails} ===')
sys.exit(0 if fails == 0 else 1)
