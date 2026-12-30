# -*- coding: utf-8 -*-
"""PC 海报墙版只读自检（默认只查大小与结构，--full 才重算两张 ISO 的 SHA256）"""
import os, sys, hashlib, string

FULL = '--full' in sys.argv
PC_ROOT = r'F:\BD海报墙_空之境界'
SRC = r'C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat'
EXPECT_ISO = {
    os.path.join(PC_ROOT, '空之境界_BD1.iso'): (14664138752, '3DA00CFBE50269A82F4E0A3157C980418D2BD9EDE36994C53B4EE781C9FEB7FF'),
    os.path.join(PC_ROOT, '空之境界_BD2.iso'): (15843852288, 'B3A2D1A5A069298847B4C92FF2415555F4D856DC7CBF73D8E6FBF00F23B627E5'),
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

def find_disc(tag):
    for d in string.ascii_uppercase:
        p = os.path.join(d + ':\\', 'KNOKAI_TAG.txt')
        if os.path.exists(p) and open(p, encoding='ascii', errors='replace').read().strip() == tag:
            return d + ':'
    return None

for label, eps in [('BD1', range(1, 6)), ('BD2', range(6, 9))]:
    drv = find_disc(label)
    if not drv:
        print(f'[SKIP] {label} 未挂载（双击 ISO 挂载后可再测）')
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
