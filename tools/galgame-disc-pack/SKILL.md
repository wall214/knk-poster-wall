---
name: galgame-disc-pack
description: 把 Windows 游戏文件夹（Galgame/视觉小说/独立游戏为主）改造成「可直接刻到光盘、插盘即玩」的发行形态：游戏从「我的文档」里的可写目录运行、存档留在我的文档、首次运行自动生成桌面图标、带图标的启动 EXE 放在游戏文件夹外面、光盘在「此电脑」显示中文卷标和自定义图标；并能构建 ISO 与用 ImgBurn 刻录。当用户说「把游戏刻成光盘」「做成可直接刻录的版本」「插盘即玩」「存档放我的文档」「第一次运行生成桌面图标」「启动器打包成 exe」「改光盘卷标/图标」「autorun」「刻 ISO」「刻到 DVD/蓝光」时使用。
---

# 游戏光盘化改造

把游戏目录改造成"光盘只读也能玩、存档进我的文档"的形态，再打成 ISO 刻盘。

## 目标形态

游戏根目录（刻进光盘的内容）：

```
launch.ps1              建运行目录、复制小文件、建链接、写桌面图标、启动游戏
local-launch.ps1        桌面图标指向它：自动找盘符后转调 launch.ps1
启动游戏.bat            ASCII 外壳，调 launch.ps1
启动游戏.exe            带图标的启动器（双击即用，不用翻 bat）
autorun.inf             UTF-16LE，写中文卷标 + icon=game.ico
game.ico                从主程序提取的多尺寸图标
光盘使用说明.txt         给玩家看的说明
```

游戏文件夹的**父目录**放 `启动-<游戏名>.exe`，不进内层目录就能启动。

我的文档里生成运行目录 `我的文档\<游戏名>`：小文件真实复制（约 10–30MB），
素材大目录用 junction、单个大文件用符号链接指向光盘，存档目录保持真实文件夹。

## 步骤

### 0. 勘察（必做）

1. 找主程序：列出 `*.exe`，排除 `設定/设定/チェック/检查/工具` 之类辅助程序；
   有汉化版时文件名常带 `chs/cn/汉化`。
2. 判引擎（决定哪些算大文件）：
   - `*.xp3` + `plugin\` → 吉里吉里/KiriKiri Z
   - `*.rpa` 或 `renpy\` → Ren'Py
   - `resources\app.asar` → Electron
   - `UnityPlayer.dll` → Unity
3. **实测存档落点**：后台启动一次主程序，等 25–45 秒，看哪里新增文件：
   游戏目录下 `savedata*`？还是 `我的文档\<厂商名>\`？以实测为准，别只看配置文件。
4. 测链接能力（不提权）：
   ```powershell
   cmd /c mklink "<测试文件链接>" "<已有文件>"
   cmd /c mklink /J "<测试目录联接>" "<已有目录>"
   ```
   失败就先开 Windows 开发者模式，或让用户以管理员身份运行一次。
5. 量体积，按 `references/pitfalls.md` 的容量表选介质。

### 1. 生成改造文件

```powershell
& <skill>\scripts\New-DiscPack.ps1 `
  -GameDir  'D:\Games\某游戏' `
  -GameName '中文游戏名' `
  -MainExe  'game_chs.exe' `
  -BigDirs  @('arc') `
  -SaveDirs @('savedata','savedata_cn') `
  -VerifyFiles @('game_chs.exe','data.xp3','arc\bgimage.xp3') `
  -SpeedNote '6.0GB'
```

- `-GameName` 同时作为我的文档目录名和卷标（卷标控制在 30 字符内）
- `-BigDirs`：整体做目录联接的素材目录（KiriKiri 常见 `arc`；Ren'Py 可留空）
- `-SaveDirs`：运行期可写目录，内容不复制；不写则默认空
- `-VerifyFiles`：启动前必须能访问的文件，选 3–4 个代表性资源
- `-Label` 可单独指定卷标；`-SkipSetup` 只生成文件不初始化

数组参数必须在**当前 PowerShell 会话内**直接调用脚本（如上写法）；
用 `powershell -File ... -BigDirs @('a','b')` 这种跨进程方式传数组会被拆成多个位置参数，
只会绑定第一个值，其余会被后面的参数吃掉。需要跨进程时改用 `-BigDirs 'a,b'` 并在脚本里拆分，
或把调用包成一行 `& script.ps1 ...` 在同一会话里执行。

脚本保证 UTF-8 BOM 的 ps1、ASCII 的 bat、UTF-16LE 的 autorun.inf，
并自动提取图标、编译启动器、放外部 EXE、写说明文件。

### 2. 验证（必须真跑一次）

1. 双击 `启动游戏.exe`，等 30–45 秒确认窗口标题是游戏本体、进程响应正常。
2. 检查 `我的文档\<游戏名>`：主程序与 plugin 已复制、素材目录是链接、
   存档目录是真实文件夹且游戏已写入初始存档。
3. 检查桌面生成了 `游戏名.lnk`，图标为游戏图标。
4. 关掉游戏再继续。

### 3. 构建 ISO

```powershell
& <skill>\scripts\Build-Iso.ps1 `
  -SrcDir  'D:\Games\某游戏' `
  -IsoPath 'D:\某游戏_刻录.iso' `
  -Label   '中文游戏名' `
  -IsoLabel 'GAMENAME'
```

默认排除 `savedata`、`savedata_cn`，避免把测试存档烧进盘。
脚本自动点掉 ImgBurn 确认框并写日志；产物体积要与介质容量核对。

### 4. 刻录

```powershell
& <skill>\scripts\Burn-Disc.ps1 -IsoPath 'D:\某游戏_刻录.iso' -Drive E: -Speed 4x
```

默认不校验（加 `-Verify` 才校验）。脚本自动点掉
"You should have selected the MDS file" 确认框；遇到 I/O 错误框点「取消」中止而非重试。

刻完核对卷标：

```powershell
Get-Volume -DriveLetter E | Select FileSystemLabel,FileSystem,Size
```

## 硬性规则

成因见 `references/pitfalls.md`，以下四条不能破：

1. **已整体联接的大目录，内部文件绝不能再建链接** —— 路径会穿回源目录，
   先删原文件、再生成 0 字节自链接，会毁掉游戏资源。模板已内置跳过逻辑，别改。
2. `.ps1` 写 UTF-8 **带 BOM**；`.bat` 纯 ASCII+CRLF；`autorun.inf` UTF-16LE。
3. 删任何路径前先看 `ReparsePoint` 属性；链接用 `[IO.File]::Delete` / `[IO.Directory]::Delete`。
4. 存档目录必须真实存在，不能是 junction/符号链接。

## 常见变体

- **多语言/多版本**：同一目录再放一份 bat 调 `launch.ps1 -Exe "<另一个 exe>"`，
  并用同名规则编译第二个启动器（`assets\Launcher.cs` 按自身文件名找同名 bat）。
- **超大游戏**：超过 8.5GB 用 BD-R 25G；不要试图拆两张盘直读（现代引擎不支持跨盘取资）。
- **Electron/Ren'Py**：素材多为单个大文件或 `game\` 目录，`-BigDirs` 按实际目录给。
- **光盘图标不刷新**：资源管理器按盘符缓存图标，见 pitfalls 第四节，不是打包错误。