$shim = Split-Path -Parent $MyInvocation.MyCommand.Path
$name = Split-Path -Leaf $shim

# 候选来源：上次记录的路径 + 当前所有光驱盘符（兼容换盘后盘符变化）
$cands = @()
$marker = Join-Path $shim '.source'
if (Test-Path -LiteralPath $marker) {
    $cands += (Get-Content -LiteralPath $marker -Raw -Encoding UTF8).Trim()
}
Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=5' -ErrorAction SilentlyContinue | ForEach-Object {
    $root = $_.DeviceID + '\'
    $cands += ($root + $name)
    $cands += $root
}

$found = $null
foreach ($c in $cands) {
    if ($c -and (Test-Path -LiteralPath (Join-Path $c 'launch.ps1'))) { $found = $c; break }
}

if (-not $found) {
    Write-Host ""
    Write-Host "  没找到游戏光盘/源目录，请先把光盘放进光驱，再双击桌面上的图标。" -ForegroundColor Yellow
    Write-Host ""
    Start-Sleep -Seconds 10
    exit 1
}

& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $found 'launch.ps1')