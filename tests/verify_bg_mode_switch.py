# -*- coding: utf-8 -*-
"""验证 PC 版主页背景「剪辑 PV / 原生黑白片头」按钮与快捷键切换"""
import sys, os, time, tempfile, json
sys.path.insert(0, r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test')
import test_v3_features as t3

PC = sys.argv[1] if len(sys.argv) > 1 else r'F:\BD海报墙_空之境界'
PC2 = sys.argv[2] if len(sys.argv) > 2 else None
OUT = r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test'

STATE_JS = '''(() => {
  const vis = Array.from(document.querySelectorAll('.home-vid')).find(v => v.classList.contains('visible'));
  return {
    btnExists: !!document.getElementById('bgModeBtn'),
    btnText: document.getElementById('bgModeText') ? document.getElementById('bgModeText').textContent : '',
    mode: localStorage.getItem('knk_home_bg_mode'),
    visSrc: vis ? vis.getAttribute('src') : null,
    readyState: vis ? vis.readyState : -1,
    paused: vis ? vis.paused : true,
    err: vis && vis.error ? vis.error.code : null,
    nativeCount: (MENU.nativeBg || []).length,
    btnRect: (()=>{ const r=document.getElementById('bgModeBtn').getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height}; })(),
    screenW: window.innerWidth
  };
})()'''

fails = 0
base_port = 9271
for tag in ['BD1', 'BD2']:
    disc_dir = PC2 if (tag == 'BD2' and PC2) else (os.path.join(PC, tag) if os.path.isdir(os.path.join(PC, tag)) else PC)
    prof = os.path.join(tempfile.gettempdir(), f'knk_bgmode_{tag}_{int(time.time())}')
    port = base_port + (0 if tag == 'BD1' else 1)
    p = ws = bws = None
    try:
        p, ws, bws, hwnd = t3.start_menu(disc_dir, port, prof)
        time.sleep(2.0)
        s0 = ws.eval(STATE_JS)
        print(f'[{tag}] initial:', json.dumps(s0, ensure_ascii=False))
        if not s0['btnExists'] or s0['nativeCount'] < 3:
            print(f'[{tag}] FAIL missing bg mode button or nativeBg list'); fails += 1
        if s0['btnRect']['x'] + s0['btnRect']['w'] > s0['screenW'] or s0['btnRect']['w'] < 40:
            print(f'[{tag}] FAIL button off-screen'); fails += 1

        # 1. switch to native via button click
        ws.eval('document.getElementById("bgModeBtn").click()')
        time.sleep(2.5)
        s1 = ws.eval(STATE_JS)
        print(f'[{tag}] after click (native):', json.dumps(s1, ensure_ascii=False))
        if s1['mode'] != 'native' or s1['btnText'] != '背景：原生片头' or not (s1['visSrc'] or '').startswith('assets/native_bg/') or s1['readyState'] < 2 or s1['err']:
            print(f'[{tag}] FAIL did not switch to native background properly'); fails += 1
        t3.save_pw(hwnd, os.path.join(OUT, f'bgmode_native_{tag}.jpg'))

        # 2. select a disc then backToGrid -> should keep native preference
        first_ep = 'EP01' if tag == 'BD1' else 'EP06'
        ws.eval(f'selectDisc("{first_ep}")')
        time.sleep(1.5)
        ws.eval('backToGrid()')
        time.sleep(2.0)
        s2 = ws.eval(STATE_JS)
        print(f'[{tag}] after select+backToGrid:', s2['mode'], s2['visSrc'])
        if s2['mode'] != 'native' or not (s2['visSrc'] or '').startswith('assets/native_bg/'):
            print(f'[{tag}] FAIL native mode lost after backToGrid'); fails += 1

        # 3. switch back via keyboard B -> pv
        ws.eval('window.dispatchEvent(new KeyboardEvent("keydown",{key:"b"}))')
        time.sleep(2.0)
        s3 = ws.eval(STATE_JS)
        print(f'[{tag}] after B key (pv):', s3['mode'], s3['btnText'], s3['visSrc'])
        if s3['mode'] != 'pv' or not (s3['visSrc'] or '').startswith('media/pv/'):
            print(f'[{tag}] FAIL B key did not restore pv background'); fails += 1
        t3.save_pw(hwnd, os.path.join(OUT, f'bgmode_pv_{tag}.jpg'))

        t3.close_menu(disc_dir, p, ws, bws, tag)
        p = None
    finally:
        if p is not None:
            try: t3.close_menu(disc_dir, p, ws, bws, tag)
            except Exception: pass

print('=== BG MODE SWITCH VERIFY FAILS =', fails, '===')
sys.exit(0 if fails == 0 else 1)
