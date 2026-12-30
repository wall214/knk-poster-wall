param(
    [Parameter(Mandatory = $true)][string]$GameDir,
    [Parameter(Mandatory = $true)][string]$GameName,
    [Parameter(Mandatory = $true)][string]$MainExe,
    [string[]]$BigDirs = @(),
    [string[]]$SaveDirs = @(),
    [string[]]$VerifyFiles = @(),
    [string]$Label = '',
    [string]$SpeedNote = '6.0GB',
    [string]$SaveNote = '',
    [switch]$SkipSetup,
    [switch]$NoExternalExe
)

$ErrorActionPreference = 'Stop'
$skillRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$assets = Join-Path $skillRoot 'assets'
$bin = Join-Path $skillRoot 'bin'
$csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'

if (-not $Label) { $Label = $GameName }
$GameDir = (Resolve-Path -LiteralPath $GameDir).Path.TrimEnd('\')

function Step([string]$m) { Write-Host "== $m" -ForegroundColor Cyan }
function Arr([string[]]$v) { if (-not $v -or $v.Count -eq 0) { '@()' } else { '@(' + (($v | ForEach-Object { "'" + $_ + "'" }) -join ', ') + ')' } }

if (-not (Test-Path -LiteralPath (Join-Path $GameDir $MainExe))) {
    throw "主程序不存在: $MainExe"
}

Step '生成 launch.ps1'
$tpl = [IO.File]::ReadAllText((Join-Path $assets 'launch.ps1.template'), [Text.UTF8Encoding]::new($false))
$tpl = $tpl.Replace('__MAIN_EXE__', $MainExe).Replace('__GAME_NAME__', $GameName)
$tpl = $tpl.Replace('__BIG_DIRS__', (Arr $BigDirs)).Replace('__SAVE_DIRS__', (Arr $SaveDirs)).Replace('__VERIFY_FILES__', (Arr $VerifyFiles))
[IO.File]::WriteAllText((Join-Path $GameDir 'launch.ps1'), $tpl, [Text.UTF8Encoding]::new($true))

Step '复制 local-launch.ps1'
$loc = [IO.File]::ReadAllText((Join-Path $assets 'local-launch.ps1'), [Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $GameDir 'local-launch.ps1'), $loc, [Text.UTF8Encoding]::new($true))

Step '写 启动游戏.bat / autorun.inf'
[IO.File]::WriteAllText((Join-Path $GameDir '启动游戏.bat'), [IO.File]::ReadAllText((Join-Path $assets '启动游戏.bat'), [Text.Encoding]::ASCII), [Text.Encoding]::ASCII)
$au = "[AutoRun]`r`nlabel=$Label`r`nicon=game.ico`r`n"
[IO.File]::WriteAllText((Join-Path $GameDir 'autorun.inf'), $au, [Text.UnicodeEncoding]::new($false, $true))

Step '准备 IconExtract.exe'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$iexe = Join-Path $bin 'IconExtract.exe'
if (-not (Test-Path -LiteralPath $iexe)) {
    & $csc /nologo /target:exe /r:System.Drawing.dll "/out:$iexe" (Join-Path $assets 'IconExtract.cs') 2>&1 | Out-Null
    if (-not (Test-Path -LiteralPath $iexe)) { throw 'IconExtract 编译失败' }
}

Step '提取游戏图标 game.ico'
$ico = Join-Path $GameDir 'game.ico'
& $iexe (Join-Path $GameDir $MainExe) $ico 2>&1 | Select-Object -Last 1
if (-not (Test-Path -LiteralPath $ico)) { throw '图标提取失败' }

Step '编译 启动游戏.exe（带图标）'
$exe = Join-Path $GameDir '启动游戏.exe'
& $csc /nologo /target:winexe /optimize+ /r:System.Windows.Forms.dll "/win32icon:$ico" "/out:$exe" (Join-Path $assets 'Launcher.cs') 2>&1 | Out-Null
if (-not (Test-Path -LiteralPath $exe)) { throw '启动器编译失败' }

if (-not $NoExternalExe) {
    Step '在游戏文件夹外放一个启动 EXE'
    $parent = Split-Path -Parent $GameDir
    Copy-Item -LiteralPath $exe -Destination (Join-Path $parent ("启动-" + $GameName + '.exe')) -Force
}

Step '写 光盘使用说明.txt'
if (-not $SaveNote) { $SaveNote = "- 我的文档\$GameName（游戏存档/设置）" }
$readme = [IO.File]::ReadAllText((Join-Path $assets 'readme.template.txt'), [Text.UTF8Encoding]::new($false))
$readme = $readme.Replace('__GAME_NAME__', $GameName).Replace('__LABEL__', $Label).Replace('__SIZE_NOTE__', $SpeedNote).Replace('__SAVE_NOTE__', $SaveNote)
[IO.File]::WriteAllText((Join-Path $GameDir '光盘使用说明.txt'), $readme, [Text.UTF8Encoding]::new($true))

if (-not $SkipSetup) {
    Step '初始化运行目录（launch.ps1 -SetupOnly）'
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $GameDir 'launch.ps1') -SetupOnly
    if ($LASTEXITCODE -ne 0) { throw "launch.ps1 -SetupOnly 失败，退出码 $LASTEXITCODE" }
}

Write-Host ''
Write-Host '改造完成。下一步：' -ForegroundColor Green
Write-Host "  1) 手动启动一次验证: $exe"
Write-Host "  2) 检查存档落点是否在「我的文档」"
Write-Host "  3) 构建 ISO: Build-Iso.ps1 -SrcDir `"$GameDir`" -IsoPath <输出.iso> -Label `"$Label`""
Write-Host "  4) 刻录: Burn-Disc.ps1 -IsoPath <输出.iso> -Drive E:"