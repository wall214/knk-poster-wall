from pathlib import Path
import subprocess, concurrent.futures, math, json
from PIL import Image, ImageDraw

root = next(Path(r"F:\空之境界").glob("*DBD-Raws*"))
work = Path(r"F:\BD海报墙_空之境界")
tools = work / "_tools"
ffmpeg = tools / "ffmpeg" / "bin" / "ffmpeg.exe"
ffprobe = tools / "ffmpeg" / "bin" / "ffprobe.exe"
shared = work / "_shared_media"
shared.mkdir(parents=True, exist_ok=True)
cand = tools / "bg_candidates"
cand.mkdir(parents=True, exist_ok=True)

pvs = {}
for p in (root / "PV").glob("*.mkv"):
    for n in range(1, 8):
        tag = f"][{n:02d}]["
        if tag in p.name:
            pvs[n] = p

dur_cache = {}
def duration(p):
    key = str(p)
    if key not in dur_cache:
        out = subprocess.check_output([str(ffprobe), "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)], text=True)
        dur_cache[key] = float(out.strip())
    return dur_cache[key]

jobs = []
for n, src in sorted(pvs.items()):
    jobs.append((n, src, 0, None))

def transcode(job):
    n, src, ss, t = job
    dst = shared / f"EP{n:02d}_pv.mp4"
    cmd = [str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error"]
    if ss:
        cmd += ["-ss", str(ss), "-t", str(t)]
    cmd += ["-i", str(src), "-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(dst)]
    if ss:
        # add fades for self-made preview
        cmd = [str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-ss", str(ss), "-t", str(t), "-i", str(src), "-vf", f"scale=1280:-2,fade=t=in:st=0:d=2,fade=t=out:st={t-3}:d=3", "-af", f"afade=t=in:st=0:d=2,afade=t=out:st={t-3}:d=3", "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(dst)]
    subprocess.run(cmd, check=True)
    return dst.name, round(dst.stat().st_size / 1024 / 1024, 1)

ep8 = next(p for p in root.glob("*.mkv") if "][08][" in p.name)
jobs.append((8, ep8, 240, 90))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    for name, mb in ex.map(transcode, jobs):
        print(f"transcoded {name}: {mb} MB", flush=True)

# Extract candidate background frames (1920px JPEG)
cand_files = []
for n in range(1, 9):
    src = pvs[n] if n in pvs else shared / "EP08_pv.mp4"
    d = duration(src)
    ratios = (0.18, 0.45, 0.72) if n in pvs else (0.15, 0.5, 0.85)
    for idx, r in enumerate(ratios):
        out = cand / f"ep{n:02d}_{idx}.jpg"
        subprocess.run([str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{d*r:.2f}", "-i", str(src), "-frames:v", "1", "-vf", "scale=1600:-2", "-q:v", "2", str(out)], check=True)
        cand_files.append(out)

# Contact sheet
cols, tw, th = 3, 480, 290
rows = 8
sheet = Image.new("RGB", (cols * tw, rows * th), (18, 17, 20))
draw = ImageDraw.Draw(sheet)
for i, f in enumerate(cand_files):
    n = i // 3 + 1
    idx = i % 3
    im = Image.open(f).convert("RGB")
    im = im.resize((tw - 16, int((tw - 16) * im.height / im.width)))
    x = (i % cols) * tw + 8
    y = (n - 1) * th + 6
    sheet.paste(im, (x, y))
    draw.text((x + 4, y + im.height + 6), f"{f.stem} (click EP{n:02d})", fill=(240, 230, 215))
sheet_path = Path(r"C:\Users\熊天宇\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\pv_frames_sheet.jpg")
sheet.save(sheet_path, quality=86)
print("sheet:", sheet_path, flush=True)

# Circular transparent disc cutouts from original Disc scans
disc_dir = root / "Scans" / "Scan" / "Disc"
out_disc_dir = shared / "discs"
out_disc_dir.mkdir(parents=True, exist_ok=True)
for n in range(1, 9):
    src = disc_dir / f"{n:03d}.jpg"
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    # poster images already near square with disc filling frame; center crop square and circular mask
    side = min(w, h)
    # In original scan, detect non-white bounding box to crop exact disc circle
    rgb = im.convert("RGB")
    small = rgb.resize((300, int(300 * h / w)))
    px = small.load()
    xs, ys = [], []
    for yy in range(small.height):
        for xx in range(small.width):
            r, g, b = px[xx, yy]
            if min(r, g, b) < 225 and (max(r, g, b) - min(r, g, b) > 12 or min(r, g, b) < 175):
                xs.append(xx); ys.append(yy)
    if xs:
        sx = w / small.width; sy = h / small.height
        cx, cy = (min(xs) + max(xs)) / 2 * sx, (min(ys) + max(ys)) / 2 * sy
        radius = min(max(xs) - min(xs), max(ys) - min(ys)) / 2 * min(sx, sy)
    else:
        cx, cy, radius = w / 2, h / 2, side / 2
    box = (int(cx - radius), int(cy - radius), int(cx + radius), int(cy + radius))
    crop = im.crop(box).resize((900, 900), Image.Resampling.LANCZOS)
    mask = Image.new("L", (900, 900), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((8, 8, 892, 892), fill=255)
    # punch spindle hole (real disc hole ~12% of diameter -> ~7% of radius in scan hub)
    md.ellipse((450 - 34, 450 - 34, 450 + 34, 450 + 34), fill=0)
    crop.putalpha(mask)
    crop.save(out_disc_dir / f"EP{n:02d}.png", optimize=True)
    print(f"disc EP{n:02d} crop box={box}", flush=True)

# durations and sizes of main features
meta = {}
for n in range(1, 9):
    p = next(x for x in root.glob("*.mkv") if f"][{n:02d}][" in x.name)
    d = duration(p)
    meta[f"EP{n:02d}"] = {"duration": round(d, 1), "size": p.stat().st_size}
ep_remix = next(p for p in root.glob("*.mkv") if "][Remix][" in p.name)
meta["Remix"] = {"duration": round(duration(ep_remix), 1), "size": ep_remix.stat().st_size}
ep_tokuten = next((root / "特典映像").glob("*.mkv"))
meta["Tokuten"] = {"duration": round(duration(ep_tokuten), 1), "size": ep_tokuten.stat().st_size}
(shared / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
print("meta saved", flush=True)
