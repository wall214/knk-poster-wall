# -*- coding: utf-8 -*-
"""备份静态版输出并重建带 Menu FX 的两张 BDMV 盘"""
from pathlib import Path
import shutil, os, sys, time

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

for tag in ("BD1_OUT", "BD2_OUT"):
    out = ROOT / tag
    iso = out / ("KNK_BD1_MOVIE.iso" if tag == "BD1_OUT" else "KNK_BD2_MOVIE.iso")
    iso_bak = out / (iso.stem + "_static_backup.iso")
    bdmv = out / "BDMV"
    bdmv_bak = out / "BDMV_static_backup"
    if iso.exists() and not iso_bak.exists():
        shutil.move(str(iso), str(iso_bak))
        print(f"moved {iso.name} -> {iso_bak.name}", flush=True)
    if bdmv.exists() and not bdmv_bak.exists():
        shutil.move(str(bdmv), str(bdmv_bak))
        print(f"moved BDMV -> {bdmv_bak.name}", flush=True)

import build_disc

t0 = time.time()
r1 = build_disc.build_and_export("bd1")
r2 = build_disc.build_and_export("bd2")
print(f"=== FX REBUILD ALL DONE in {(time.time()-t0)/60:.1f} min ===", flush=True)
print(r1["iso_path"], r1["iso_gb"])
print(r2["iso_path"], r2["iso_gb"])
