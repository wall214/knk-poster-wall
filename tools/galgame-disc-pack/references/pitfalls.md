# 踩坑与排错清单

## 一、改造阶段（会毁数据，最高优先级）

### 1. 大目录联接 + 内部文件再建链接 = 源文件被清空
真实事故：`arc` 整体做成 junction 后，脚本又遍历 `arc\*.xp3` 建符号链接。
链接路径 `我的文档\游戏\arc\bgimage.xp3` 会穿过 junction 落到源目录，于是：

1. `Test-Path` 认为目标存在 → 先删（`Remove-Item` / `[IO.File]::Delete`）
2. 再执行 `mklink <同一路径> <同一路径>` → 生成指自己的空链接

结果：源 xp3 被删，目录里只剩 0 字节自链接。
**规则**：凡是放进 `-BigDirs` 的目录，遍历大文件时必须 `continue` 跳过其整棵子树。
模板 `assets/launch.ps1.template` 已内置该判断，不要改写这段逻辑。

残余补救：被 `Remove-Item` 删的文件在回收站（但单文件超过回收站上限的会被永久删除，无法找回）；
必须回到原始压缩包/安装包重新解出。

### 2. 删除前必须判断 ReparsePoint
`Remove-Item` 对链接会删目标吗？——对符号链接，`Remove-Item` 通常只删链接，
但对自链接/悬空链接行为不稳定。统一用：

```powershell
$it = Get-Item -LiteralPath $p -Force
if ($it.Attributes -band [IO.FileAttributes]::ReparsePoint) { [IO.File]::Delete($p) }  # 文件
if ($it.Attributes -band [IO.FileAttributes]::ReparsePoint) { [IO.Directory]::Delete($p, $false) }  # 目录联接
```

### 3. .ps1 必须带 UTF-8 BOM
Windows PowerShell 5.1 读无 BOM 的 UTF-8 会按 ANSI 解析，中文字符串被截断后引号错位，
报 `Unexpected token`。写文件统一：

```powershell
[IO.File]::WriteAllText($p, $t, [Text.UTF8Encoding]::new($true))
```

### 4. .bat 必须纯 ASCII + CRLF
bat 里有中文且没有 chcp 会乱码；`启动游戏.bat` 只用英文提示。

### 5. autorun.inf 必须 UTF-16LE（带 BOM）
中文卷标用 ANSI 写入会变乱码；`icon=` 用相对文件名（`icon=game.ico`），
不要写带全角字符的 exe 名。

### 6. 启动器图标别用错 ico
多个游戏并行处理时，`yuno-build\game.ico` 之类旧路径极易被抓错。
编译前先按 MD5 核对：从 exe 提图 → 与目标 `game.ico` 比对。

### 7. 存档目录不能做成链接
游戏会在自身目录下写 `savedata*`。若把该目录做成 junction，存档会写回源目录/光盘。
必须保持为运行目录里的真实文件夹，并在复制阶段跳过其内容。

## 二、ISO 构建阶段

- **必须** `/BUILDINPUTMODE STANDARD /BUILDOUTPUTMODE IMAGEFILE`；
  写 `/BUILD OUTPUTIMAGE` 会让 ImgBurn 停在欢迎页、参数全被忽略。
- `Start-Process -ArgumentList` 传数组会把 `"ISO9660 + UDF"` 和带空格的中文卷标拆散，
  必须手工拼成**单个字符串**并自带引号。
- BUILD 会弹 "Image Information" 确认框，必须用 `EnumWindows`+`EnumChildWindows`
  找「确定/OK」发 `BM_CLICK(0x00F5)` 自动点掉（模板已带 `DiscBuildWatch`）。
- 卷标里带全角/中文没问题，但 ISO9660 卷标要另给纯 ASCII（如 `ROLEPLAYER`）。
- 构建前先剔除运行期目录（`savedata`、`savedata_cn`），否则测试存档会被烧进盘。

## 三、刻录阶段

- **先确认盘是空白盘**。刻前在 ImgBurn 主界面看右侧 Disc Information：
  `Status: Empty` 才能写；出现 `Status: Incomplete` / `Disc Not Empty` / `Eraseable: No`
  说明是上次写失败或用过的盘（DVD±R DL 不可擦），必须换新盘。
  这种盘上写镜像会直接失败并留下新的 incomplete session。
- WRITE 会弹 "You should have selected the MDS file..." 确认框，点「确定」即可继续。
- 遇到含「重试/Retry」+「取消/Cancel」的 I/O 错误框，必须点「取消」中止，
  不要点重试（会反复重试同一坏区）。
- `RESERVE TRACK / Logical Block Address out of Range` = 镜像比盘大，
  数据未写入、盘未损坏；换更大容量介质重来。
- **IMAPI 不可信**：`IMAPI2.MsftDiscFormat2Data.CurrentPhysicalMediaType` 会把空白双层 DVD
  误报成单层，对 BD-RE XL 直接返回空、容量 0。判断盘片类型请让 ImgBurn 打开后停在
  写入界面（或 `/MODE DISCOVERY` **不带** `/START`），看右侧 Disc Information。
- **绝对不要发 `/MODE DISCOVERY /START`**：Discovery 模式的「START」是写入测试，
  会以整张盘容量写满测试图案（实测 4,173,824 扇区 / 27 分 49 秒），把空白 DVD+R DL
  一次报废，盘内无文件系统、Windows 根本不挂载 E:，日志里写的是
  `Source File: -==/\/[DISCOVERY IMAGE]\/\==-`。只是要看盘片信息时，打开 GUI 就够了。
- 因此不建议用 IMAPI 轮询「等空白盘再自动刻」——BD-RE XL 永远检测不到，监视会一直空转。
- 低速（4x）+ 不校验是速度与安全的折中；BD-RE 可反复擦写，适合先试刻。

## 四、Windows 行为

- Win10/11 默认关闭光盘自动运行（NoDriveTypeAutoRun），插盘不会自动跑程序，
  但**卷标和盘符图标仍生效**。
- 光驱图标按盘符缓存：换盘后常显示上一张盘的图标。
  `ie4uinit.exe -show` → 重启资源管理器 → 重启电脑，逐级尝试。
- 一个物理光盘只有一个盘符/卷标，无法在一张盘上装出两个盘符的"分盘"效果。

## 五、介质容量对照

| 介质 | 可用容量 | 适配 |
| --- | --- | --- |
| CD-R | 700MB | 小游戏 |
| DVD-R / DVD+R | 4.38GiB | ≤4.3GB |
| DVD+R DL | 8.5GB（4,173,824 扇区） | ≤8.1GB |
| BD-R / BD-RE 25G | 23.3GiB | ≤22GB |
| BD-R XL / BD-RE XL | 100/128GB | 大合集 |

镜像扇区数 × 2048 = 镜像字节数；刻前用 ISO 实际大小对比上表，别只信资源管理器显示的 GB。