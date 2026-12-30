# -*- coding: utf-8 -*-
"""Kodi 实测 v3 BDMV 挂载盘：主页、特别收录入口高亮、特别收录页显示与按钮导航"""
import os, sys, time, subprocess, ctypes

sys.path.insert(0, r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test')
import test_v3_features as t3
import test_native_playback as t

APP = r'F:\空之境界_BDMV主机版\_tools\kodi\app'
KODI = os.path.join(APP, 'kodi.exe')
OUT = r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test'
DISC = sys.argv[1] if len(sys.argv) > 1 else 'G:'
TAG = sys.argv[2] if len(sys.argv) > 2 else 'BD1'

subprocess.run(['taskkill', '/F', '/IM', 'kodi.exe'], capture_output=True)
time.sleep(2)

ud = os.path.join(APP, 'userdata')
os.makedirs(ud, exist_ok=True)
gs = os.path.join(ud, 'guisettings.xml')
if not os.path.exists(gs):
    open(gs, 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<settings version="2">\n'
        '  <section name="player">\n'
        '    <category name="discs">\n'
        '      <setting id="bluraymenu" default="true">true</setting>\n'
        '    </category>\n'
        '  </section>\n'
        '</settings>\n')

url = f'bluray://{DISC.replace(":", "%3A")}/'
print('Launching Kodi:', url, flush=True)
p = subprocess.Popen([KODI, url], cwd=APP)
time.sleep(22)

u32 = ctypes.windll.user32
u32.SetCursorPos(1400, 850)

def key(vk, n=1, pause=0.7):
    for _ in range(n):
        u32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.08)
        u32.keybd_event(vk, 0, 2, 0)
        time.sleep(pause)

def shot(name):
    wins = [w for w in t.enum_top_windows() if w['vis'] and ('kodi' in w['title'].lower() or 'knk' in w['title'].lower())]
    if wins:
        dst = os.path.join(OUT, name)
        t3.save_pw(wins[0]['hwnd'], dst)
        print('Saved', dst, os.path.getsize(dst), flush=True)
    else:
        print('No Kodi window found!', flush=True)

key(0x1B, 1, 1.5)  # ESC dismiss overlays
u32.SetCursorPos(1400, 850)
shot(f'kodi_v3_{TAG}_main.jpg')

key(0x28, 1, 2.0)  # DOWN -> extras button highlighted
shot(f'kodi_v3_{TAG}_extras_hl.jpg')

key(0x0D, 1, 6.0)  # ENTER -> extras page 1
shot(f'kodi_v3_{TAG}_extras_p1.jpg')

key(0x28, 1, 1.5)  # DOWN -> next bonus button
shot(f'kodi_v3_{TAG}_extras_p1_down.jpg')

subprocess.run(['taskkill', '/F', '/IM', 'kodi.exe'], capture_output=True)
print('Kodi closed.', flush=True)
