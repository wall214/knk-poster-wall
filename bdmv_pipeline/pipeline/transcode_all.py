from pathlib import Path
import subprocess, glob, os, json, time, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(r"F:\空之境界_BDMV主机版")
MEDIA = ROOT / "media"
LOGS = ROOT / "logs"
MEDIA.mkdir(parents=True, exist_ok=True)
LOGS.mkdir(parents=True, exist_ok=True)

FF = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffprobe.exe"

src_root = Path(glob.glob(r"F:\空之境界\*DBD-Raws*")[0])


def find_main(n: int) -> Path:
    tag = f"][{n:02d}]["
    hits = [p for p in src_root.glob("*.mkv") if tag in p.name]
    assert hits, f"missing main ep {n}"
    return hits[0]


remix_hits = [p for p in src_root.glob("*.mkv") if "][Remix][" in p.name]
tok_hits = list((src_root / "特典映像").glob("*.mkv"))
assert remix_hits and tok_hits

ITEMS = []
for n in range(1, 9):
    ITEMS.append((f"EP{n:02d}", find_main(n)))
ITEMS.append(("REMIX", remix_hits[0]))
ITEMS.append(("TOKUTEN", tok_hits[0]))


def probe_audio_channels(src: Path) -> int:
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "json", str(src)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stdout)
    return int(j["streams"][0].get("channels") or 6)


def encode_one(key: str, src: Path):
    v_out = MEDIA / f"{key}.264"
    a_out = MEDIA / f"{key}.ac3"
    marker = MEDIA / f"{key}.done.json"
    if marker.exists() and v_out.exists() and a_out.exists() and v_out.stat().st_size > 1_000_000 and a_out.stat().st_size > 100_000:
        print(f"[SKIP] {key} already done ({v_out.stat().st_size/1024**2:.1f} MB video)", flush=True)
        return key, True, "skipped"
    v_tmp = MEDIA / f"{key}.part.264"
    a_tmp = MEDIA / f"{key}.part.ac3"
    for p in (v_tmp, a_tmp):
        if p.exists():
            try: p.unlink()
            except OSError: pass
    ch = probe_audio_channels(src)
    abit = "640k" if ch >= 6 else "448k"
    ach = 6 if ch >= 6 else 2
    vf = "scale=in_range=tv:out_range=tv:out_color_matrix=bt709,format=yuv420p"
    cmd = [
        FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
        "-map", "0:v:0", "-an", "-vf", vf, "-r", "24000/1001",
        "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq", "-profile:v", "high", "-level:v", "4.1",
        "-rc", "vbr", "-b:v", "7M", "-maxrate", "16M", "-bufsize", "32M", "-g", "24", "-bf", "2", "-flags", "+cgop",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-threads", "4", "-f", "h264", str(v_tmp),
        "-map", "0:a:0", "-vn", "-c:a", "ac3", "-b:a", abit, "-ar", "48000", "-ac", str(ach), "-f", "ac3", str(a_tmp),
    ]
    t0 = time.time()
    print(f"[START] {key} ({src.name[:50]}) t={time.strftime('%H:%M:%S')}", flush=True)
    logf = LOGS / f"{key}.ffmpeg.log"
    with open(logf, "w", encoding="utf-8") as lf:
        r = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
    dt = time.time() - t0
    if r.returncode != 0:
        err = logf.read_text(encoding="utf-8", errors="replace")[-1000:]
        print(f"[FAIL] {key} rc={r.returncode}: {err}", flush=True)
        return key, False, err
    v_tmp.replace(v_out)
    a_tmp.replace(a_out)
    info = {
        "key": key, "src": str(src), "video": str(v_out), "audio": str(a_out),
        "video_bytes": v_out.stat().st_size, "audio_bytes": a_out.stat().st_size,
        "audio_channels": ach, "encode_seconds": round(dt, 1),
    }
    marker.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    mb = (info["video_bytes"] + info["audio_bytes"]) / 1024**2
    print(f"[DONE] {key} took {dt/60:.1f} min -> total {mb:.0f} MB", flush=True)
    return key, True, info


if __name__ == "__main__":
    t_all = time.time()
    print(f"=== Starting BDMV transcode of {len(ITEMS)} items (2 parallel NVENC workers) at {time.strftime('%H:%M:%S')} ===", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(encode_one, k, s) for k, s in ITEMS]
        for f in as_completed(futs):
            results.append(f.result())
            print(f"Completed count: {len(results)}/{len(ITEMS)}, elapsed {(time.time()-t_all)/60:.1f} min", flush=True)
    ok_all = all(r[1] for r in results)
    summary = {
        "ok": ok_all, "elapsed_min": round((time.time() - t_all) / 60, 2),
        "items": {k: {"video_bytes": (MEDIA / f"{k}.264").stat().st_size if (MEDIA / f"{k}.264").exists() else 0,
                      "audio_bytes": (MEDIA / f"{k}.ac3").stat().st_size if (MEDIA / f"{k}.ac3").exists() else 0}
                  for k, _ in ITEMS},
    }
    (ROOT / "transcode_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== TRANSCODE ALL DONE, ok =", ok_all, "elapsed_min =", summary["elapsed_min"], "===", flush=True)
    sys.exit(0 if ok_all else 1)
