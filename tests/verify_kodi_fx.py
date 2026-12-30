# -*- coding: utf-8 -*-
"""Kodi 实测 FX 版挂载盘：验证 PV 动态背景不遮挡 UI + 圆碟选中放大 + 详情页跳转"""
import os, sys, time, subprocess, ctypes

sys.path.insert(0, r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test')
import test_v3_features as t3
import test_native_playback as t

APP = r'F:\空之境界_BDMV主机版\_tools\kodi\app'
KODI = os.path.join(APP, 'kodi.exe')
OUT = r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test'
DISC = sys.argv[1] if len(sys.argv) > 1 else 'I:'

subprocess.run(['taskkill', '/F', '/IM', 'kodi.exe'], capture_output=True)
time.sleep(2)

# Ensure portable userdata enables bluray menu and skips first-run wizard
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
time.sleep(20)

u32 = ctypes.windll.user32
u32.SetCursorPos(1400, 850)  # center-ish, away from left sidebar

def key(vk, n=1, pause=0.6):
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

# Dismiss any popup with ESC
key(0x1B, 1, 1.0)
u32.SetCursorPos(1400, 850)
key(0x09, 1, 1.5)   # TAB / or arrow RIGHT below
key(0x27, 1, 2.0)   # RIGHT -> move highlight to next disc (selected zoom state)
shot('kodi_fx_home_right.jpg')
key(0x27, 1, 2.0)   # RIGHT again -> another disc
shot('kodi_fx_home_right2.jpg')
key(0x0D, 1, 6.0)   # ENTER -> detail page
shot('kodi_fx_detail.jpg')

subprocess.run(['taskkill', '/F', '/IM', 'kodi.exe'], capture_output=True)
print('Kodi closed.', flush=True)
