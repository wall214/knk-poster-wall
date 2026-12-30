param(
    [Parameter(Mandatory = $true)][string]$IsoPath,
    [string]$Drive = 'E:',
    [string]$Speed = '4x',
    [switch]$Verify,
    [string]$LogPath = '',
    [int]$TimeoutMin = 90
)

$ErrorActionPreference = 'Continue'
$img = 'C:\Program Files (x86)\ImgBurn\ImgBurn.exe'
if (-not (Test-Path -LiteralPath $img)) { throw "没找到 ImgBurn: $img" }
if (-not (Test-Path -LiteralPath $IsoPath)) { throw "ISO 不存在: $IsoPath" }
if (-not $LogPath) { $LogPath = [IO.Path]::ChangeExtension($IsoPath, '.burn.log') }
$verifyArg = if ($Verify) { 'YES' } else { 'NO' }

function Log([string]$m) {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m
    Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
}

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class DiscBurnWatch {
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr l);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr p, EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  public static List<string> Tick(uint target) {
    var acts = new List<string>();
    EnumWindows((h, l) => {
      uint wp; GetWindowThreadProcessId(h, out wp);
      if (wp != target || !IsWindowVisible(h)) return true;
      IntPtr ok = IntPtr.Zero, cancel = IntPtr.Zero; bool hasRetry = false;
      var texts = new List<string>();
      EnumChildWindows(h, (ch, cl) => {
        if (!IsWindowVisible(ch)) return true;
        var sb = new StringBuilder(256); GetWindowText(ch, sb, 256);
        var t = sb.ToString().Trim();
        if (t.Length > 0) texts.Add(t);
        if (t == "OK" || t == "确定") ok = ch;
        if (t == "重试" || t == "Retry") hasRetry = true;
        if (t == "取消" || t == "Cancel") cancel = ch;
        return true;
      }, IntPtr.Zero);
      if (hasRetry && cancel != IntPtr.Zero) { SendMessage(cancel, 0x00F5, IntPtr.Zero, IntPtr.Zero); acts.Add("I/O 错误，已点[取消]中止: " + string.Join(" | ", texts)); }
      else if (ok != IntPtr.Zero) { SendMessage(ok, 0x00F5, IntPtr.Zero, IntPtr.Zero); acts.Add("点击[确定]: " + string.Join(" | ", texts)); }
      return true;
    }, IntPtr.Zero);
    return acts;
  }
}
"@

Set-Content -LiteralPath $LogPath -Value ("=== 刻录开始 " + (Get-Date) + " ===") -Encoding UTF8
Get-Process ImgBurn -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Log ("ISO: {0:N3} GB" -f ((Get-Item $IsoPath).Length / 1GB))

$arg = '/MODE WRITE /SRC "{0}" /DEST {1} /SPEED {2} /VERIFY {3} /START /CLOSESUCCESS /WAITFORMEDIA /IGNORELOCKVOLUME' -f $IsoPath, $Drive, $Speed, $verifyArg
Log "ARG: $arg"
$p = Start-Process -FilePath $img -ArgumentList $arg -PassThru
Log ("ImgBurn PID=" + $p.Id)

$deadline = (Get-Date).AddMinutes($TimeoutMin)
$last = 0
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    try { foreach ($a in [DiscBurnWatch]::Tick([uint32]$p.Id)) { Log $a } } catch {}
    $el = [int]((Get-Date) - $p.StartTime).TotalSeconds
    if ($el - $last -ge 30) {
        $last = $el
        $vol = Get-Volume -DriveLetter ($Drive.TrimEnd(':')) -ErrorAction SilentlyContinue
        $lbl = if ($vol -and $vol.FileSystemLabel) { $vol.FileSystemLabel } else { '<未挂载>' }
        Log ("刻录中... {0}s, {1} 卷标='{2}'" -f $el, $Drive, $lbl)
    }
    Start-Sleep -Seconds 3
}
if (-not $p.HasExited) { Log "WRITE 超时($TimeoutMin min)，终止"; try { $p.Kill() } catch {}; exit 20 }
Log ("WRITE 退出码=" + $p.ExitCode)
Start-Sleep -Seconds 4
$vol = Get-Volume -DriveLetter ($Drive.TrimEnd(':')) -ErrorAction SilentlyContinue
if ($vol) { Log ("刻后 {0} 卷标='{1}' 文件系统={2} 大小={3:N2}GB" -f $Drive, $vol.FileSystemLabel, $vol.FileSystem, ($vol.Size / 1GB)) }
Log '=== 刻录编排结束 ==='