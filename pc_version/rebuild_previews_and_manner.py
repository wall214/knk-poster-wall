import os, subprocess
from pathlib import Path
from PIL import Image, ImageDraw

root = next(Path(r"F:\空之境界").glob("*DBD-Raws*"))
shared = Path(r"F:\BD海报墙_空之境界\_shared_media")
ff = r"F:\BD海报墙_空之境界\_tools\ffmpeg\bin\ffmpeg.exe"

# 1. Preserve original manner clips (the old *_pv.mp4 files, which are 剧场礼仪 chibi shorts) BEFORE overwriting
manner_dir = shared / "manner"
manner_dir.mkdir(exist_ok=True)
for n in range(1, 8):
    src = shared / f"EP{n:02d}_pv.mp4"
    dst = manner_dir / f"manner_{n:02d}.mp4"
    if dst.exists():
        dst.unlink()
    os.link(src, dst)
print("Preserved 7 manner clips as hardlinks in", manner_dir)

# 2. Build ~70s (2 x 35s) real feature previews for EP01-08 using curated still anchor timestamps
anchors = {1: 1400, 2: 2100, 3: 2500, 4: 1300, 5: 2400, 6: 2900, 7: 1200, 8: 420}
def ep_src(n):
    return next(p for p in root.glob("*.mkv") if f"][{n:02d}][" in p.name)

for n in range(1, 9):
    src = ep_src(n)
    a = anchors[n]
    s1 = max(20, a - 18)
    s2 = max(30, a + 55)
    tmp_out = shared / f"EP{n:02d}_preview_new.mp4"
    # Two 35s segments, 0.4s cross/black fade between them, 1920x1080 exact, H.264 yuv420p + AAC faststart
    fc = (
        "[0:v]trim=start=%.2f:duration=35,setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=24000/1001,"
        "fade=t=in:st=0:d=0.4,fade=t=out:st=34.5:d=0.5,format=yuv420p[v0];"
        "[0:a]atrim=start=%.2f:duration=35,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[a0];"
        "[0:v]trim=start=%.2f:duration=35,setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=24000/1001,"
        "fade=t=in:st=0:d=0.5,fade=t=out:st=34.5:d=0.5,format=yuv420p[v1];"
        "[0:a]atrim=start=%.2f:duration=35,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[a1];"
        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    ) % (s1, s1, s2, s2)
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(tmp_out)]
    print(f"Encoding EP{n:02d} preview from s1={s1:.0f}s s2={s2:.0f}s ...", flush=True)
    subprocess.run(cmd, check=True)
    final_p = shared / f"EP{n:02d}_pv.mp4"
    if final_p.exists():
        final_p.unlink()
    os.replace(tmp_out, final_p)
    print(f"  -> replaced {final_p} ({final_p.stat().st_size//1048576} MB)")

# 3. Contact sheet of new previews at 12s and 52s (4 rows x 4 cols)
frames = []
outdir = Path(r"F:\BD海报墙_空之境界\_tools\inspect_tokuten")
for n in range(1, 9):
    p = shared / f"EP{n:02d}_pv.mp4"
    for t in (12, 52):
        f = outdir / f"newpv_EP{n:02d}_{t}.jpg"
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t), "-i", str(p), "-frames:v", "1", "-vf", "scale=480:-1", "-q:v", "3", str(f)], check=True)
        frames.append((f"EP{n:02d} t={t}s", Image.open(f)))
w, h = frames[0][1].size
cols = 4
rows = 4
sheet = Image.new("RGB", (cols*w, rows*(h+24)), (18,18,18))
d = ImageDraw.Draw(sheet)
for i, (label, im) in enumerate(frames):
    x, y = (i % cols)*w, (i // cols)*(h+24)
    sheet.paste(im, (x, y))
    d.text((x+6, y+h+4), label, fill=(255,235,170))
sheet.save(outdir / "new_previews_sheet.jpg", quality=88)
print("Contact sheet saved")
