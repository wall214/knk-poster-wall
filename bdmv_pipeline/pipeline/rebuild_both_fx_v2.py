# -*- coding: utf-8 -*-
"""清理无 UI 的合成版残留，全新导出带 UI+PV 背景与放大选中的两张 BDMV ISO"""
from pathlib import Path
import shutil, os, sys, time

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

DISCARD = ROOT / "_discard_old_builds"
DISCARD.mkdir(parents=True, exist_ok=True)

for tag, isoname in (("BD1_OUT", "KNK_BD1_MOVIE.iso"), ("BD2_OUT", "KNK_BD2_MOVIE.iso")):
    out = ROOT / tag
    ts = int(time.time())
    bdmv = out / "BDMV"
    if bdmv.exists():
        bak = DISCARD / f"{tag}_BDMV_{ts}"
        shutil.move(str(bdmv), str(bak))
        print(f"moved old {tag} BDMV -> _discard_old_builds/{bak.name}", flush=True)
    iso = out / isoname
    if iso.exists():
        bak_iso = DISCARD / f"{tag}_{isoname}.{ts}.bak"
        shutil.move(str(iso), str(bak_iso))
        print(f"moved old {tag} ISO -> _discard_old_builds/{bak_iso.name}", flush=True)
    for p in list(out.glob("BDMV_failed_*")):
        shutil.move(str(p), str(DISCARD / f"{tag}_{p.name}_{ts}"))
        print(f"moved failed leftover {p.name}", flush=True)

import build_disc
t0 = time.time()
r1 = build_disc.build_and_export("bd1")
r2 = build_disc.build_and_export("bd2")
print(f"=== FX v2 FULL REBUILD DONE in {(time.time()-t0)/60:.1f} min ===", flush=True)
print(r1["iso_path"], r1["iso_gb"])
print(r2["iso_path"], r2["iso_gb"])
