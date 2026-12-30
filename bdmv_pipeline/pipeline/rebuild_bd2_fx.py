# -*- coding: utf-8 -*-
"""单独重建 BD2 FX 版（清理上次失败残留目录后全新导出）"""
from pathlib import Path
import shutil, os, sys, time

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

out = ROOT / "BD2_OUT"
bdmv = out / "BDMV"
if bdmv.exists():
    bak = out / f"BDMV_failed_{int(time.time())}"
    shutil.move(str(bdmv), str(bak))
    print(f"moved stale BDMV -> {bak.name}", flush=True)
iso = out / "KNK_BD2_MOVIE.iso"
if iso.exists():
    iso.unlink()

import build_disc
t0 = time.time()
r = build_disc.build_and_export("bd2")
print(f"=== BD2 FX REBUILD DONE in {(time.time()-t0)/60:.1f} min ===", flush=True)
print(r["iso_path"], r["iso_gb"])
