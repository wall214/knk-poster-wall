from PIL import Image
from pathlib import Path
d = Path(r"F:\BD海报墙_空之境界\_verify_pv_fix2")
names = [
    "01_点击EP02_背景正片预览播放",
    "02_查看PV全屏正片片段预览",
    "03_按ESC后浮层消失回到EP02菜单",
    "04_播放这集_海报墙最小化纯mpv全屏",
    "05_关闭播放器_海报墙自动恢复",
    "06_特别收录_剧场礼仪短片归入附赠",
]
for n in names:
    src = d / f"{n}.png"
    dst = d / f"{n}.jpg"
    Image.open(src).convert("RGB").save(dst, "JPEG", quality=88, optimize=True)
    print(dst.name, dst.stat().st_size)
