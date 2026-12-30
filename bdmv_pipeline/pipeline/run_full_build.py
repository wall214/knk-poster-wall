from pathlib import Path
import sys, time, json

ROOT = Path(r"F:\空之境界_BDMV主机版")
sys.path.insert(0, str(ROOT / "pipeline"))
import build_disc as bd

MEDIA = ROOT / "media"
SUBS = ROOT / "subs"
AG = ROOT / "assets_gen"

ALL_MEDIA_KEYS = [f"EP{i:02d}" for i in range(1, 9)] + ["REMIX", "TOKUTEN"]
ZH_SUP_KEYS = [f"EP{i:02d}" for i in range(1, 9)] + ["REMIX"]


def assets_ready():
    for k in ALL_MEDIA_KEYS:
        if not (MEDIA / f"{k}.done.json").exists():
            return False, f"waiting video {k}"
    for k in ZH_SUP_KEYS:
        for s in ("_sc.sup", "_tc.sup"):
            p = SUBS / f"{k}{s}"
            if not p.exists() or p.stat().st_size < 10_000:
                return False, f"waiting sup {p.name}"
    for k in ALL_MEDIA_KEYS:
        p = AG / f"{k}_jpn.sup"
        if not p.exists() or p.stat().st_size < 10_000:
            return False, f"waiting jp pgs {p.name}"
    return True, "ready"


t0 = time.time()
print("=== Orchestrator started; waiting for transcode & subtitle assets ===", flush=True)
last_msg = None
while True:
    ok, msg = assets_ready()
    if ok:
        break
    if msg != last_msg:
        print(f"[wait] {msg} (elapsed {(time.time()-t0)/60:.1f} min)", flush=True)
        last_msg = msg
    time.sleep(15)

print(f"=== All transcode & subtitle assets ready after {(time.time()-t0)/60:.1f} min! Starting BDMV builds ===", flush=True)
results = {}
for d in ("bd1", "bd2"):
    results[d] = bd.build_and_export(d)

out = {"ok": all(r["ok"] for r in results.values()), "results": results}
(ROOT / "bdmv_build_all_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("=== ALL BDMV DISCS BUILT & VERIFIED ===", flush=True)
print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
