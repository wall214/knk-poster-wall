from pathlib import Path
import sys, os, time
from concurrent.futures import ProcessPoolExecutor, as_completed

ROOT = Path(r"F:\空之境界_BDMV主机版")
SUBS = ROOT / "subs"
OBA_SRC = Path(r"F:\空之境界_BDMV主机版\_tools\OpenBDAuth-src\OpenBDAuth-main")
NOTO = r"F:\BD海报墙_空之境界\BD1\assets\fonts\NotoSerifSC-VF.ttf"


def init_worker():
    sys.path.insert(0, str(OBA_SRC))
    os.chdir(str(OBA_SRC))
    from PIL import ImageFont
    from modules.subtitles import srt_to_sup as m

    def cjk_serif_font(text: str, font_size: int = 48):
        f = ImageFont.truetype(NOTO, font_size)
        try:
            f.set_variation_by_axes([500])
        except Exception:
            pass
        return f

    m.get_subtitle_font = cjk_serif_font


def do_one(srt_path_str: str, sup_path_str: str):
    sys.path.insert(0, str(OBA_SRC))
    from modules.subtitles.srt_to_sup import convert_srt_to_sup
    srt = Path(srt_path_str)
    sup = Path(sup_path_str)
    marker = sup.with_suffix(".done.txt")
    if marker.exists() and sup.exists() and sup.stat().st_size > 10_000:
        return (sup.name, True, "cached")
    t0 = time.time()
    tmp_sup = sup.with_suffix(".part.sup")
    convert_srt_to_sup(str(srt), str(tmp_sup), fps=23.976, font_size=46)
    tmp_sup.replace(sup)
    dt = time.time() - t0
    marker.write_text(f"{dt:.1f}s", encoding="utf-8")
    return (sup.name, True, f"{dt:.1f}s, {sup.stat().st_size/1024**2:.1f} MB")


if __name__ == "__main__":
    jobs = []
    for key in [f"EP{i:02d}" for i in range(1, 9)] + ["REMIX"]:
        for lang in ["sc", "tc"]:
            srt = SUBS / f"{key}_{lang}.srt"
            sup = SUBS / f"{key}_{lang}.sup"
            if srt.exists() and srt.stat().st_size > 50:
                jobs.append((str(srt), str(sup)))
            else:
                print("missing srt, skip:", srt.name, flush=True)
    t0 = time.time()
    print(f"=== Generating {len(jobs)} Chinese PGS .sup tracks with 2 workers ===", flush=True)
    done = 0
    with ProcessPoolExecutor(max_workers=2, initializer=init_worker) as ex:
        futs = [ex.submit(do_one, a, b) for a, b in jobs]
        for f in as_completed(futs):
            name, ok, info = f.result()
            done += 1
            print(f"[SUP {done}/{len(jobs)}] {name}: {info}", flush=True)
    print(f"=== SUP GENERATION DONE in {(time.time()-t0)/60:.1f} min ===", flush=True)
