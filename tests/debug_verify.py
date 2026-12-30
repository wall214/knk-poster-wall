# -*- coding: utf-8 -*-
"""只读 debug 验证：PC 海报墙 + BDMV 主机版"""
import os, sys, json, hashlib, glob, re, subprocess
from datetime import datetime

EXPECT_PC = {
    'E:/menu_host.exe': '092C6F7B15A2C841E135F96DFCE7730068C08FE9FC87317CD5FA32C6CE6974D8',
    'G:/menu_host.exe': '092C6F7B15A2C841E135F96DFCE7730068C08FE9FC87317CD5FA32C6CE6974D8',
}
EXPECT_ISO = {
    r'F:\BD海报墙_空之境界\空之境界_BD1.iso': (14664138752, 'EFF54F6D8F727CD88224EF936B2D55CDDE909B8A3B3342118268B59B91B7C472'),
    r'F:\BD海报墙_空之境界\空之境界_BD2.iso': (15843852288, '130AD7D71429C538DB7C24478815AB94FF40A62BBE5ACE74AB720DBC5376306A'),
    r'F:\空之境界_BDMV主机版\BD1_OUT\KNK_BD1_MOVIE.iso': (19936444416, '95C4DCF544E278872201EC46AA6ABDBB4BA3674D94585E2A4A447ABE61D1B5CB'),
    r'F:\空之境界_BDMV主机版\BD2_OUT\KNK_BD2_MOVIE.iso': (19857604608, '1EE5FB1FB23B47CF7214E6EBBD1FF10AA77E132803244C5A389DB8A53B6D3FD7'),
}

def sha256(path, chunk=4 * 1024 * 1024):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()

def chk(name, ok, extra=''):
    print(('[PASS] ' if ok else '[FAIL] ') + name + ((' | ' + extra) if extra else ''))
    return bool(ok)

def main():
    print('=== DEBUG VERIFY', datetime.now().isoformat(timespec='seconds'), '===')
    fails = 0

    print('\n--- 1. PC 挂载盘 / 宿主 / 前端 ---')
    for drv, expect_tag in [('E:', 'BD1'), ('G:', 'BD2')]:
        tag = os.path.join(drv, 'KNOKAI_TAG.txt')
        host = os.path.join(drv, 'menu_host.exe')
        idx = os.path.join(drv, 'index.html')
        ok_tag = os.path.exists(tag) and open(tag, encoding='utf-8-sig', errors='replace').read().strip() == expect_tag
        fails += not chk(f'{drv} KNOKAI_TAG={expect_tag}', ok_tag)
        ok_host = os.path.exists(host) and sha256(host) == EXPECT_PC[drv + '/menu_host.exe']
        fails += not chk(f'{drv} menu_host.exe SHA256', ok_host,
                         sha256(host) if os.path.exists(host) else 'MISSING')
        txt = open(idx, encoding='utf-8', errors='replace').read() if os.path.exists(idx) else ''
        markers = {
            'bgmNowTag': 'bgmNowTag' in txt,
            'bgmVolSlider': 'bgmVolSlider' in txt,
            'homeVidA/B': 'homeVidA' in txt and 'homeVidB' in txt,
            'nodownload': 'nodownload' in txt,
            'embed=false': 'embed=false' in txt or 'embed: false' in txt,
            'apiPlay即时静音': 'embedPlaying = true; updateBgm();' in txt,
            '返回光盘阵列按钮': 'btnBackGrid' in txt and '返回光盘阵列' in txt,
            '每集BGM映射': 'assets/bgm/' in txt and 'EP08' in txt,
        }
        for k, v in markers.items():
            fails += not chk(f'{drv} index.html {k}', v)
        bgms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(drv, 'assets', 'bgm', 'EP*.mp3')))
        expect_bgms = ['EP01.mp3', 'EP02.mp3', 'EP03.mp3', 'EP04.mp3', 'EP05.mp3'] if drv == 'E:' else ['EP06.mp3', 'EP07.mp3', 'EP08.mp3']
        fails += not chk(f'{drv} 本盘每集BGM完整', bgms == expect_bgms, ','.join(bgms))
        uosc = os.path.join(drv, 'player', 'mpv_uosc')
        u_files = {
            'mpv.conf': os.path.join(uosc, 'mpv.conf'),
            'input.conf': os.path.join(uosc, 'input.conf'),
            'uosc.lua': os.path.join(uosc, 'scripts', 'uosc', 'main.lua'),
            'thumbfast.lua': os.path.join(uosc, 'scripts', 'thumbfast.lua'),
            'FSRCNNX': os.path.join(uosc, 'shaders', 'FSRCNNX_x2_8_0_4_1.glsl'),
            '播放器设置.txt': os.path.join(drv, '播放器设置.txt'),
        }
        for k, p in u_files.items():
            fails += not chk(f'{drv} 内置播放器 {k}', os.path.exists(p))

    print('\n--- 2. 源码关键逻辑 ---')
    src = r'C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat'
    cs = open(os.path.join(src, 'MenuHost.cs'), encoding='utf-8', errors='replace').read()
    for k, pat in [
        ('useEmbed=false', 'bool useEmbed = false;'),
        ('POST /api/stop', 'path == "/api/stop"'),
        ('外部mpv-lazy回退', 'ResolvePlayerBinary'),
        ('干净Edge配置', '--disable-component-extensions-with-background-pages'),
        ('bundled-uosc', 'mpv_uosc'),
    ]:
        fails += not chk(f'MenuHost.cs {k}', pat in cs)
    tpl = open(os.path.join(src, 'menu_template.html'), encoding='utf-8', errors='replace').read()
    fails += not chk('menu_template.html 即时静音', 'embedPlaying = true; updateBgm();' in tpl)

    FAST = '--fast' in sys.argv
    print('\n--- 3. ISO 哈希（' + ('仅大小，--fast' if FAST else '全量读取') + '） ---')
    for p, (sz, digest) in EXPECT_ISO.items():
        if not os.path.exists(p):
            fails += not chk(os.path.basename(p), False, 'MISSING')
            continue
        actual_sz = os.path.getsize(p)
        actual_sha = 'SKIP' if FAST else sha256(p)
        fails += not chk(os.path.basename(p) + (' 大小' if FAST else ' 大小+SHA256'),
                         actual_sz == sz and (FAST or actual_sha == digest),
                         f'{actual_sz} {actual_sha}')

    print('\n--- 4. BDMV 结构（构建目录 + 挂载盘） ---')
    for tag, mnt in [('BD1_OUT', 'H:'), ('BD2_OUT', 'I:')]:
        for label, root in [('BUILD', os.path.join(r'F:\空之境界_BDMV主机版', tag)), ('MOUNT', mnt)]:
            bd = os.path.join(root, 'BDMV')
            checks = {
                'index.bdmv': os.path.join(bd, 'index.bdmv'),
                'MovieObject.bdmv': os.path.join(bd, 'MovieObject.bdmv'),
                'PLAYLIST': os.path.join(bd, 'PLAYLIST'),
                'STREAM': os.path.join(bd, 'STREAM'),
                'CLIPINF': os.path.join(bd, 'CLIPINF'),
                'META/DL': os.path.join(bd, 'META', 'DL'),
                'CERTIFICATE': os.path.join(root, 'CERTIFICATE'),
            }
            for k, p in checks.items():
                n = len(os.listdir(p)) if os.path.isdir(p) else -1
                fails += not chk(f'{tag} {label} {k}', os.path.exists(p) and n != 0, f'items={n}')
        br = os.path.join(r'F:\空之境界_BDMV主机版', tag, 'build_result.json')
        if os.path.exists(br):
            data = json.load(open(br, encoding='utf-8-sig'))
            fails += not chk(f'{tag} simulator_ok + 5 scenarios',
                             data.get('ok') and data.get('simulator_ok') and len(data.get('scenarios_passed', [])) >= 5,
                             ','.join(data.get('scenarios_passed', [])))
        sr = os.path.join(r'F:\空之境界_BDMV主机版', tag, 'simulate_report.txt')
        if os.path.exists(sr):
            lines = open(sr, encoding='utf-8', errors='replace').read().splitlines()
            print(f'  [INFO] {tag} simulate_report lines={len(lines)}')
            for ln in lines[:8]:
                print('        ', ln[:160])

    print('\n--- 5. 运行态（只读） ---')
    try:
        import urllib.request
        for port in [8136, 8137, 8138, 8139, 8140, 8080]:
            try:
                r = urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=0.6)
                print(f'  [INFO] health port {port}: {r.read().decode("utf-8", "replace")[:200]}')
            except Exception:
                pass
    except Exception as e:
        print('  [INFO] health probe err', e)
    try:
        out = subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq menu_host.exe', '/FO', 'CSV', '/NH'],
                                      stderr=subprocess.DEVNULL)
        txt = out.decode('gbk', 'replace').strip()
        print('  [INFO] menu_host.exe:', txt if txt else '(none)')
    except Exception as e:
        print('  [INFO] tasklist err', e)

    print('\n=== SUMMARY: FAILS =', fails, '===')
    return 0 if fails == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
