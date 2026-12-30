from pathlib import Path
import subprocess, shutil, hashlib, sys

src = Path(r"C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat")
stage_tools = Path(r"F:\BD海报墙_空之境界\_tools")
compiler = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319") / ("c" + "sc.exe")
out_new = stage_tools / "menu_host_new.exe"

cmd = [
    str(compiler), "/nologo", "/target:winexe", "/codepage:65001",
    r"/win32icon:F:\BD海报墙_空之境界\BD1\disc.ico",
    f"/out:{out_new}",
    "/r:System.Web.Extensions.dll", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll",
    str(src / "MenuHost.cs"),
]
r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
print("compile rc =", r.returncode)
print(r.stdout)
print(r.stderr)
if r.returncode != 0:
    sys.exit(1)

shutil.copy2(out_new, stage_tools / "menu_host.exe")
local_tools = src / "_tools"
local_tools.mkdir(exist_ok=True)
shutil.copy2(stage_tools / "menu_host.exe", local_tools / "menu_host.exe")

r2 = subprocess.run([sys.executable, str(src / "deploy_final.py")], cwd=str(src), capture_output=True, text=True, encoding='utf-8', errors='replace')
print("deploy rc =", r2.returncode)
print(r2.stdout)
print(r2.stderr)
if r2.returncode != 0:
    sys.exit(2)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

print("SHA256 tools :", sha(stage_tools / "menu_host.exe"))
print("SHA256 BD1   :", sha(r"F:\BD海报墙_空之境界\BD1\menu_host.exe"))
print("SHA256 BD2   :", sha(r"F:\BD海报墙_空之境界\BD2\menu_host.exe"))
print("embed=false in BD1 index:", "payload.embed=false" in Path(r"F:\BD海报墙_空之境界\BD1\index.html").read_text(encoding="utf-8"))
