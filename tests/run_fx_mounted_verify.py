# -*- coding: utf-8 -*-
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import debug_bdmv_mount as m

f = 0
f += m.verify('BD1', 'I:', [1, 2, 3, 4, 5])
f += m.verify('BD2', 'H:', [6, 7, 8])

# Extract frame from menu m2ts (00007.m2ts = detail EP01 / first detail menu playlist stream)
ff = r'F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe'
out_dir = os.path.dirname(os.path.abspath(__file__))
for tag, drv, m2ts in [('fx_mounted_main_bd1', 'I:', '00006.m2ts'),
                       ('fx_mounted_detail_ep01', 'I:', '00007.m2ts'),
                       ('fx_mounted_main_bd2', 'H:', '00006.m2ts')]:
    src = os.path.join(drv + '\\', 'BDMV', 'STREAM', m2ts)
    if not os.path.exists(src):
        # fallback: find smallest non-tiny menu m2ts
            cands = sorted((os.path.join(drv + '\\', 'BDMV', 'STREAM', x) for x in os.listdir(os.path.join(drv + '\\', 'BDMV', 'STREAM')) if x.endswith('.m2ts')), key=os.path.getsize)
            src = next(p for p in cands if os.path.getsize(p) > 5_000_000)
    dst = os.path.join(out_dir, tag + '.jpg')
    subprocess.run([ff, '-y', '-ss', '5', '-i', src, '-frames:v', '1', '-q:v', '2', dst],
                   check=True, capture_output=True)
    print('[FRAME]', tag, '->', dst, os.path.getsize(dst), 'bytes')

print('\n=== FX MOUNT VERIFY FAILS =', f, '===')
sys.exit(0 if f == 0 else 1)
