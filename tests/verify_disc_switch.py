# -*- coding: utf-8 -*-
"""验证切换光盘时旧光盘归位、不与新光盘叠在一起"""
import sys, os, time, tempfile
sys.path.insert(0, r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test')
import test_v3_features as t3

PC = os.environ.get('KNK_PC_ROOT', r'F:\BD海报墙_空之境界')
OUT = r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test'

RECTS_JS = '''(() => {
  const out = {};
  document.querySelectorAll('.disc-item').forEach(el => {
    const r = el.getBoundingClientRect();
    out[el.dataset.id] = {x:r.left, y:r.top, w:r.width, h:r.height,
      opacity: getComputedStyle(el).opacity, cls: el.className,
      spinCls: el.querySelector('.disc-spin').className,
      spinTransform: getComputedStyle(el.querySelector('.disc-spin')).transform};
  });
  return out;
})()'''

def overlap(a, b):
    x1, y1 = max(a['x'], b['x']), max(a['y'], b['y'])
    x2, y2 = min(a['x']+a['w'], b['x']+b['w']), min(a['y']+a['h'], b['y']+b['h'])
    return max(0, x2-x1) * max(0, y2-y1) / max(1, min(a['w']*a['h'], b['w']*b['h']))

fails = 0
for tag, port, eps in [('BD1', 9251, ['EP01','EP02','EP03','EP04','EP05']), ('BD2', 9252, ['EP06','EP07','EP08'])]:
    disc_dir = os.environ.get('KNK_' + tag + '_ROOT', os.path.join(PC, tag))
    prof = os.path.join(tempfile.gettempdir(), f'knk_switch_{tag}_{int(time.time())}')
    p = ws = bws = None
    try:
        p, ws, bws, hwnd = t3.start_menu(disc_dir, port, prof)
        time.sleep(1.5)
        grid0 = ws.eval(RECTS_JS)
        # switch sequence EP first -> second -> third
        seq = [eps[0], eps[1], eps[2]]
        ws.eval(f'selectDisc("{seq[0]}")')
        time.sleep(1.4)
        for target in seq[1:]:
            prev = [e for e in seq if e != target and e != seq[-1]][0] if len(seq)==3 and target==seq[2] else seq[0]
            ws.eval(f'selectDisc("{target}")')
            time.sleep(1.4)
            cur = ws.eval(RECTS_JS)
            g = grid0[target]
            # check target selected at center-left, others dimmed & non-overlapping below it
            tr = cur[target]
            if abs(tr['w'] - 450) > 3 or 'selected' not in tr['cls']:
                print(f'[{tag}] FAIL {target} selected state wrong: {tr}'); fails += 1
            for k, r in cur.items():
                if k != target:
                    if r['y'] < tr['y'] + tr['h'] - 2 or 'dimmed' not in r['cls'] or 'idle-spin' in r['spinCls']:
                        print(f'[{tag}] FAIL {k} dimmed row state wrong: {r}'); fails += 1
            ids = list(cur.keys())
            max_ov = max(overlap(cur[ids[i]], cur[ids[j]]) for i in range(len(ids)) for j in range(i+1, len(ids)))
            print(f'[{tag}] after switch to {target}: max overlap ratio = {max_ov:.4f}, target rect = ({tr["x"]:.0f},{tr["y"]:.0f},{tr["w"]:.0f})')
            if max_ov > 0.001:
                print(f'[{tag}] FAIL discs overlap!')
                fails += 1
            shot = os.path.join(OUT, f'disc_switch_{tag}_{target}.jpg')
            t3.save_pw(hwnd, shot)
            print('  saved', shot)
        # back to grid
        ws.eval('backToGrid()')
        time.sleep(1.2)
        g2 = ws.eval(RECTS_JS)
        back_ok = all(abs(g2[k]['x']-grid0[k]['x'])<3 and abs(g2[k]['w']-grid0[k]['w'])<3 for k in grid0)
        print(f'[{tag}] backToGrid restored slots: {back_ok}')
        if not back_ok: fails += 1
        # close menu properly
        t3.close_menu(disc_dir, p, ws, bws, tag)
        p = None
    finally:
        if p is not None:
            try: t3.close_menu(disc_dir, p, ws, bws, tag)
            except Exception: pass

print('=== DISC SWITCH VERIFY FAILS =', fails, '===')
sys.exit(0 if fails == 0 else 1)
