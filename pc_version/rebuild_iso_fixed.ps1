$ErrorActionPreference = 'Stop'
$script = 'C:\Users\熊天宇\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\galgame-disc-pack\scripts\Build-Iso.ps1'
$jobs = @(
  @{ src = 'F:\BD海报墙_空之境界\BD1'; iso = 'F:\BD海报墙_空之境界\空之境界_BD1.iso'; label = '空之境界BD1'; isolabel = 'KNKBD1'; log = 'F:\BD海报墙_空之境界\BD1.build.log' },
  @{ src = 'F:\BD海报墙_空之境界\BD2'; iso = 'F:\BD海报墙_空之境界\空之境界_BD2.iso'; label = '空之境界BD2'; isolabel = 'KNKBD2'; log = 'F:\BD海报墙_空之境界\BD2.build.log' }
)
foreach ($j in $jobs) {
  Write-Output ("=== START " + $j.label + " " + (Get-Date -Format 'HH:mm:ss') + " ===")
  & $script -SrcDir $j.src -IsoPath $j.iso -Label $j.label -IsoLabel $j.isolabel -FileSystem 'UDF' -LogPath $j.log -TimeoutMin 40 -ExcludeTop @('savedata','savedata_cn','_retest','_test')
  $lg = Get-Content -LiteralPath $j.log -Raw -Encoding UTF8
  if ($lg -notmatch 'BUILD 退出码=0' -or $lg -notmatch 'ISO 生成成功') {
    Write-Error ("ISO build failed: " + $j.label)
    exit 1
  }
  Write-Output ("=== DONE " + $j.label + " " + (Get-Date -Format 'HH:mm:ss') + " ===")
}
Write-Output "ALL_ISO_DONE"