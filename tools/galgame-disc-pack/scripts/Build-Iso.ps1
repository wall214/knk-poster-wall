param(
    [Parameter(Mandatory = $true)][string]$SrcDir,
    [Parameter(Mandatory = $true)][string]$IsoPath,
    [Parameter(Mandatory = $true)][string]$Label,
    [string]$IsoLabel = '',
    [string[]]$ExcludeTop = @('savedata', 'savedata_cn'),
    [string]$FileSystem = 'ISO9660 + UDF',
    [string]$LogPath = '',
    [int]$TimeoutMin = 40
)

$ErrorActionPreference = 'Continue'
$img = 'C:\Program Files (x86)\ImgBurn\ImgBurn.exe'
if (-not (Test-Path -LiteralPath $img)) { throw "没找到 ImgBurn: $img" }
if (-not $IsoLabel) { $IsoLabel = 'DISC' }
if (-not $LogPath) { $LogPath = [IO.Path]::ChangeExtension($IsoPath, '.build.log') }
$SrcDir = (Resolve-Path -LiteralPath $SrcDir).Path

function Log([string]$m) {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m
    Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
}

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class DiscBuildWatch {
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
      if (hasRetry && cancel != IntPtr.Zero) { SendMessage(cancel, 0x00F5, IntPtr.Zero, IntPtr.Zero); acts.Add("点击[取消]: " + string.Join(" | ", texts)); }
      else if (ok != IntPtr.Zero) { SendMessage(ok, 0x00F5, IntPtr.Zero, IntPtr.Zero); acts.Add("点击[确定]: " + string.Join(" | ", texts)); }
      return true;
    }, IntPtr.Zero);
    return acts;
  }
}
"@

Set-Content -LiteralPath $LogPath -Value ("=== ISO 构建开始 " + (Get-Date) + " ===") -Encoding UTF8
Get-Process ImgBurn -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $IsoPath) { Remove-Item -LiteralPath $IsoPath -Force }

# 只取需要刻进去的顶层项；不要把运行期的存档/日志目录烧进盘里
$top = Get-ChildItem -LiteralPath $SrcDir -Force | Where-Object { $ExcludeTop -notcontains $_.Name } | Sort-Object Name
$srcList = ($top | ForEach-Object { $_.FullName }) -join '|'
Log ("顶层项 {0} 个: {1}" -f $top.Count, (($top | ForEach-Object { $_.Name }) -join ', '))
$total = 0
foreach ($t in $top) { $total += (Get-ChildItem -LiteralPath $t.FullName -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum }
Log ("源总大小 {0:N3} GB" -f ($total / 1GB))

# 必须是单字符串参数：数组形式会把带空格的路径/卷标拆散
$arg = '/MODE BUILD /BUILDINPUTMODE STANDARD /BUILDOUTPUTMODE IMAGEFILE /SRC "{0}" /ROOTFOLDER NO /PRESERVEFULLPATHNAMES NO /RECURSESUBDIRECTORIES YES /FILESYSTEM "{4}" /UDFREVISION "2.50" /VOLUMELABEL "{1}" /VOLUMELABEL_ISO9660 "{2}" /DEST "{3}" /START /CLOSESUCCESS' -f $srcList, $Label, $IsoLabel, $IsoPath, $FileSystem

$p = Start-Process -FilePath $img -ArgumentList $arg -PassThru
Log ("BUILD PID=" + $p.Id)
$deadline = (Get-Date).AddMinutes($TimeoutMin)
$last = 0
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    try { foreach ($a in [DiscBuildWatch]::Tick([uint32]$p.Id)) { Log $a } } catch {}
    $el = [int]((Get-Date) - $p.StartTime).TotalSeconds
    if ($el - $last -ge 30) {
        $last = $el
        $cur = if (Test-Path -LiteralPath $IsoPath) { [math]::Round((Get-Item $IsoPath).Length / 1GB, 2) } else { 0 }
        Log ("构建中... {0}s, ISO {1} GB" -f $el, $cur)
    }
    Start-Sleep -Seconds 3
}
if (-not $p.HasExited) { Log 'BUILD 超时，终止'; try { $p.Kill() } catch {}; exit 10 }
Log ("BUILD 退出码=" + $p.ExitCode)
if (Test-Path -LiteralPath $IsoPath) { Log ("ISO 生成成功 {0:N3} GB" -f ((Get-Item $IsoPath).Length / 1GB)) } else { Log 'ISO 未生成'; exit 11 }
Log '=== 构建结束 ==='