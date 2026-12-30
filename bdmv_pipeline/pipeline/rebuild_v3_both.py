# -*- coding: utf-8 -*-
"""导出 v3 两张 BDMV 光盘（含特别收录分页 + SP 主页专属 BGM）到 BD1_OUT_FX / BD2_OUT_FX 并跑 v3 专项验证"""
from pathlib import Path
import shutil, sys, os, time, subprocess

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

DISCARD = ROOT / "_discard_old_builds"
DISCARD.mkdir(parents=True, exist_ok=True)

for out_name, isoname in (("BD1_OUT_FX", "KNK_BD1_MOVIE.iso"), ("BD2_OUT_FX", "KNK_BD2_MOVIE.iso")):
    out = ROOT / out_name
    out.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    bdmv = out / "BDMV"
    if bdmv.exists():
        bak = DISCARD / f"{out_name}_BDMV_{ts}"
        shutil.move(str(bdmv), str(bak))
        print(f"moved old {out_name} BDMV -> {bak.name}", flush=True)
    iso = out / isoname
    if iso.exists():
        bak_iso = DISCARD / f"{out_name}_{isoname}.{ts}.bak"
        shutil.move(str(iso), str(bak_iso))
        print(f"moved old {out_name} ISO -> {bak_iso.name}", flush=True)
    for p in list(out.glob("BDMV_failed_*")):
        shutil.move(str(p), str(DISCARD / f"{out_name}_{p.name}_{ts}"))

import build_disc
t0 = time.time()
r1 = build_disc.build_and_export("bd1", "BD1_OUT_FX")
print(f"BD1 FX done in {(time.time()-t0)/60:.1f} min: {r1['iso_bytes']}", flush=True)
t1 = time.time()
r2 = build_disc.build_and_export("bd2", "BD2_OUT_FX")
print(f"BD2 FX done in {(time.time()-t1)/60:.1f} min: {r2['iso_bytes']}", flush=True)

# Run v3 bonus & BGM verification on the exported BDMV folders
env = dict(os.environ)
cmd = [sys.executable, r"C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test\verify_v3_bdmv.py",
       str(ROOT / "BD1_OUT_FX" / "BDMV"), str(ROOT / "BD2_OUT_FX" / "BDMV")]
rc = subprocess.run(cmd, env=env).returncode
print(f"V3 BDMV VERIFY RC={rc}", flush=True)
if rc != 0:
    raise SystemExit(rc)
print("=== V3 BDMV FULL BUILD + VERIFY DONE ===", flush=True)
