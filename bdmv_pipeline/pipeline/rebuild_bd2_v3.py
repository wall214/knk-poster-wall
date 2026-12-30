# -*- coding: utf-8 -*-
"""单独重建 v3 BD2（BD1 已完成导出）并跑 v3 专项验证"""
from pathlib import Path
import sys, os, time

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
os.chdir(str(ROOT / "pipeline"))

import build_disc
t1 = time.time()
r2 = build_disc.build_and_export("bd2", "BD2_OUT_FX")
print(f"BD2 FX done in {(time.time()-t1)/60:.1f} min: {r2['iso_bytes']}", flush=True)
print("=== V3 BD2 BUILD DONE ===", flush=True)
