from pathlib import Path
import sys, subprocess, shutil

sys.path.insert(0, r"F:\空之境界_BDMV主机版\pipeline")
import build_disc as bd

mini_root = Path(r"F:\空之境界_BDMV主机版\_mini_test")
mm = mini_root / "media"
ms = mini_root / "subs"
mag = mini_root / "assets_gen"
for d in (mm, ms, mag):
    d.mkdir(parents=True, exist_ok=True)
ff = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"

for ep in [1, 2, 3, 4, 5]:
    k = f"EP{ep:02d}"
    v = mm / f"{k}.264"
    a = mm / f"{k}.ac3"
    if not v.exists():
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=24000/1001", "-t", "8", "-c:v", "libx264", "-preset", "ultrafast", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-g", "24", "-f", "h264", str(v)], check=True)
    if not a.exists():
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "8", "-ac", "2", "-c:a", "ac3", "-b:a", "192k", str(a)], check=True)
    for suf, src in [("_sc.sup", r"F:\空之境界_BDMV主机版\subs\EP01_sc.sup"), ("_tc.sup", r"F:\空之境界_BDMV主机版\subs\EP01_tc.sup")]:
        dst = ms / f"{k}{suf}"
        if not dst.exists() and Path(src).exists():
            shutil.copy2(src, dst)
    jdst = mag / f"{k}_jpn.sup"
    if not jdst.exists():
        shutil.copy2(r"F:\空之境界_BDMV主机版\_poc\zh.sup", jdst)

orig_media, orig_subs, orig_ag, orig_dur = bd.MEDIA, bd.SUBS, bd.AG, dict(bd.DUR_SEC)
bd.MEDIA, bd.SUBS, bd.AG = mm, ms, mag
bd.DUR_SEC.update({1: 8.0, 2: 8.0, 3: 8.0, 4: 8.0, 5: 8.0})
try:
    res = bd.build_and_export("bd1", out_name="_MINI_DRYRUN_OUT")
    print("MINI DRY RUN RESULT:", res)
finally:
    bd.MEDIA, bd.SUBS, bd.AG, bd.DUR_SEC = orig_media, orig_subs, orig_ag, orig_dur
