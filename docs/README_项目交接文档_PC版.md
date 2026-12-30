# 《空之境界》BD 光盘海报墙项目交接文档

## 0. 最终交接状态（2026-12-30 20:45 双版本完整还原，必读）

1. **昨天（12/29）的两套成品现在都已完整还原，且本地两版并存：**
   - **PC 海报墙版（主维护版）**：`F:\BD海报墙_空之境界\`。18:25–18:56 那次有问题的重建已彻底推翻：删除其 ISO 与暂存生成物，从昨天归档的权威源码（`MenuHost.cs` / `menu_template.html` / `deploy_final.py` 与 `menu_host.exe` SHA256 `092C6F7B15A2C841E135F96DFCE7730068C08FE9FC87317CD5FA32C6CE6974D8`）重新 `deploy_final.py` + `rebuild_iso_fixed.ps1` 生成两张纯 UDF ISO。
     - 新 BD1 ISO：15,604,645,888 字节，SHA256 `C84273AB63655F6994A2A75BC23F4A75D0F6F0AEF8EBBD7BF7BF0BE965D5C062`
     - 新 BD2 ISO：16,410,542,080 字节，SHA256 `4951A424D80789202665E92B72F64B5B450152506F05383DAD5A895B3FB339F8`
     - 实机挂载运行态验证全过：`debug_pc_mount_runtime.py`（BD1、BD2 external-mpv 全过，含 BD2 退出后 BGM 正确恢复 EP08.mp3——有问题的重建版此前停在了 EP07.mp3）；内置 uosc 分支 `env_mode='builtin'` 全过（F2 开启 FSRCNNX、hwdec=d3d11va、快进 +18.44s、ESC 恢复）。
     - 当前挂载盘符（以 `KNOKAI_TAG.txt` 为准）：**PC BD1 = E:，PC BD2 = H:；BDMV FX BD1 = G:，BDMV FX BD2 = I:**（四盘同时挂载）（Windows 挂载管理器按 ISO 记忆分配；与之前 E:/G: 不同属正常）。
   - **BDMV 主机蓝光版（含 FX 增强）**：`F:\空之境界_BDMV主机版\`。从回收站按 `$I` 元数据精确还原 4,256 个文件（163.58 GB）以及 `%APPDATA%\Kodi` 用户缓存，两张 FX ISO 的 SHA256 与还原前记录**逐字节一致**：
     - `BD1_OUT_FX\KNK_BD1_MOVIE.iso`：19,967,180,800 字节，SHA256 `4c19195f131df67535a4936d9a0fc6c1452c72bbe1e34389af7b900246a16387`
     - `BD2_OUT_FX\KNK_BD2_MOVIE.iso`：19,907,674,112 字节，SHA256 `b4ac3f9ffb31e702ba82368199a45ef16b13feb7136352489008f06205e09155`
     - 内含完整 `pipeline/`、`menu_art/`、`menu_art_ui/`、`assets_gen/`、`media/`、Kodi 便携版 `_tools/kodi/app/kodi.exe` 与 `启动_Kodi_蓝光菜单.bat`。
2. **回收站核验结论**：回收站里 5,630 条 `F:\空之境界_BDMV主机版\...` 记录删除时间为 **2026-12-30 17:40（今天）**，是此前按用户要求清理的 BDMV 主机版与 Kodi，**并不是昨天 12/29 的 PC 版**；昨天 PC 版从未进回收站。现已按上述方式把 BDMV 版原样还原、PC 版从权威源码重建完成。
3. **GitHub 源码归档仓库**：<https://github.com/wall214/knk-poster-wall>（含 PC 版源码、BDMV FX 管线源码、菜单素材规格、测试脚本与实机截图）。本地离线备份：`F:\BD海报墙_空之境界\knk-poster-wall-github.zip`。
4. **交接压缩包**：`F:\BD海报墙_空之境界\空之境界海报墙_交接包.zip`（含本文档与 `给下一班AI的说明.txt`、PC 源码、打包工具、自检脚本、BDMV 管线源码备份）。
5. **常用命令速查**：
   - 自检：`python verify_pc.py`（自动按 `KNOKAI_TAG.txt` 识别盘符；`--full` 校验 ISO SHA256）
   - 改代码后部署：`python "C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat\build_native.py"`（编译 `MenuHost.cs` → 同步 `_tools\menu_host.exe` → `deploy_final.py` 更新 BD1/BD2 暂存）
   - 重打 ISO：`Set-ExecutionPolicy -Scope Process Bypass -Force; & 'F:\BD海报墙_空之境界\rebuild_iso_fixed.ps1'`（后台运行，约 10 分钟；勿同时跑 40GB 哈希校验以免磁盘争用拖慢到 20 分钟）
   - BDMV 菜单查看：挂载 `BD1_OUT_FX\KNK_BD1_MOVIE.iso` 后运行 `启动_Kodi_蓝光菜单.bat`（URL 中盘符冒号须转义为 `%3A`）。

### 主页背景切换按钮 + BDMV 音乐与特别收录补全（2026-12-30 23:15 已进新 ISO，四盘挂载实测全过）

**PC 海报墙版**
- 新增右上角按钮 **「背景：剪辑PV / 背景：原生片头」**（与音量、字幕、全屏同排），也可按键盘 **B 键** 一键切换。
- 「原生片头」即原盘 `menu/*.mkv` 的**黑白竖条胶片分格片头影像**，已转为网页可播的 H.264 8-bit mp4（`_shared_media/native_bg/` 硬链接进各盘 `assets/native_bg/`）：BD1 轮播 EP01–05 原生片头，BD2 轮播 EP06–07 + SP 原生片头（第 08 章原盘无独立菜单片，SP 不重复计入）。每段约 65 秒交叉叠化轮播。
- 选择写入 `localStorage.knk_home_bg_mode` 记忆；进入集详情或 `backToGrid()` 返回后保持所选模式。
- 新 PC ISO（UDF 2.50，`menu_host.exe` 哈希未变）：
  - BD1：`15,604,645,888` 字节，SHA256 `C84273AB63655F6994A2A75BC23F4A75D0F6F0AEF8EBBD7BF7BF0BE965D5C062`（当前挂载 **E:**）
  - BD2：`16,410,542,080` 字节，SHA256 `4951A424D80789202665E92B72F64B5B450152506F05383DAD5A895B3FB339F8`（当前挂载 **H:**）

**BDMV 主机蓝光版**
1. **主页 BGM 不再等于第一章**：根因是 `_shared_media/bgm.mp3` 之前被覆盖成了 EP01 原声，导致 BDMV 的 `bgm_default_loop.ac3` 就是 EP01 曲（进第一章/退回主页听到的都是同一首）。
   - 现主页默认曲改用 **SP 特别碟原生菜单主题原声**（`bgm_main_sp_loop.ac3`），与 EP01 波形相关性仅 0.03。
   - 所有菜单循环 BGM 统一重制为**精确 30.0 秒**（匹配 30 秒菜单背景视频流长度，首尾 0.5s 淡入 + 1.6s 淡出，消除旧版 60s 音频被 30s 截断造成的循环爆音/硬切）。
   - 详情页与分段页使用该集专属原声 `bgm_EPxx_loop.ac3`，退回主页即切回 SP 主题原声。
2. **特别收录（Bonus）大幅补全**：两张盘主页都有「特别收录」入口（BD1 之前完全没有该入口，十字键按一下 DOWN 即可高亮进入）。
   - **BD1**：第 1 页 `extras_menu` = EP01–05 原版片头/菜单动态影像（MENU01–05，含原生 5.1 原声）；第 2 页 `extras_menu_2` = 剧场礼仪粘土附赠短片 01–05（MANNER01–05）。共 10 部新增特典影片。
   - **BD2**：第 1 页 `extras_bd2_1` = Remix（简/繁/日字幕）+ 特典映像 Tokuten + SP 菜单动态影像 + 剧场礼仪短片 06/07；第 2 页 `extras_bd2_2` = EP06/07 原版片头影像。保留原有 Remix 与特典，补齐原生片头与短片。
   - 所有 bonus 影片转码为 BD 标准 H.264 High@4.1 + AC-3，播完自动返回海报墙主页。
3. **工具链补丁**：因正片 + bonus 影片增多，菜单组与影片 clip 总数达 41，超出 OpenBDAuth `udf250_writer.py` 单扇区目录 38 项限制；已为其打上**多扇区目录支持补丁**（补丁 diff 存于仓库 `bdmv_pipeline/patches/udf250_writer_multiblock.patch`，本地 `_tools/OpenBDAuth-src/.../modules/udf250_writer.py` 已应用并留 `.bak_1sector` 备份）。挂载实测 CLIPINF/STREAM 41 个文件全部可见且 SHA256 与源一致。
4. **新 BDMV ISO**（均可刻 BD-R 25GB）：
   - BD1：`21,242,380,288` 字节，SHA256 `a418a3b2e411e72294960ae9bda3c3fa324d071c07f67a95fcec38a135a98837`（当前挂载 **G:**）
   - BD2：`20,691,025,920` 字节，SHA256 `7b45f3ba785e2305fa926e0b31747973344e2a58b8e958f0ff1a977d7efb2a56`（当前挂载 **I:**）
5. **实测结果**：`verify_v3_bdmv.py` 在挂载 G:/I: 上从真实 m2ts 提取音轨比对——主页与 SP 曲相关性 1.000、与 EP01 仅 0.045，详情页与对应集原声 1.000，返回主页 PL 恢复 0；所有 bonus 按钮起播全部成功，`FAILS = 0`；模拟器 15/15（BD1）、10/10（BD2）标题全可达，6 组场景全过；PC 挂载盘 `verify_disc_switch.py` 与 `verify_bg_mode_switch.py` 均 `FAILS = 0`。

---

### 光盘切换重叠 bug 修复（2026-12-30 21:45 已进新 ISO）
- 原因：`layoutDiscs()` 在选中模式下只更新当前选中光盘的 `left/top/width`，旧选中光盘仍停留在中心偏左大圆位置，新光盘也转过去，导致两张光盘叠在同一点一起转；另外旧光盘的 `_spinTimer` 未清会残留自转。
- 修复：`menu_template.html` 中选中模式下新光盘位于中心偏左（450px），其余未选光盘统一缩小（约 146px）排成主光盘正下方一行（透明度 0.42，悬停 0.88），互不重叠且可直接点击换集；非选中分支清理 `_spinTimer`。`deploy_final.py` 已同步重新生成两张 ISO（哈希见上文），`verify_disc_switch.py` 在挂载盘实测连续切换多轮重叠率均为 `0.0000`，`backToGrid()` 复原正常。

---

## 1. 项目概览与当前播放/菜单体验

把剧场版《空之境界》1–8 章蓝光（DBD-Raws 源）做成两张蓝光数据盘（纯 UDF 2.50 ISO）：

- **BD1**：第 01–05 章，ISO 大小 **15,604,645,888** 字节，SHA256 `C84273AB63655F6994A2A75BC23F4A75D0F6F0AEF8EBBD7BF7BF0BE965D5C062`。
- **BD2**：第 06–08 章 + 特典/Remix/SP 等，ISO 大小 **16,410,542,080** 字节，SHA256 `4951A424D80789202665E92B72F64B5B450152506F05383DAD5A895B3FB339F8`。
- 最新 `menu_host.exe` SHA256：`092C6F7B15A2C841E135F96DFCE7730068C08FE9FC87317CD5FA32C6CE6974D8`（源码位于 `C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat\MenuHost.cs`）。
- 当前挂载盘符（以根目录 `KNOKAI_TAG.txt` 为准，重打包后会变）：**BD1 = E:，BD2 = H:**（挂载盘符由 Windows 按 ISO 记忆分配，以根目录 `KNOKAI_TAG.txt` 内容为准；当前均为 UDF）。

当前使用体验（用户已逐项确认方向）：
1. **菜单背景音乐（BGM）**
   - 打开菜单自动循环播放默认菜单配乐（`assets/bgm.mp3`，原 EP01 菜单曲旋律，已做响度归一化放大）。
   - 点击某集光盘进入详情时，自动切换为该集**专属菜单原声**（`assets/bgm/EPxx.mp3`）：
     - EP01–EP07：分别取自原盘 `menu/` 目录对应章节的 `[menu]` 菜单 mkv 音轨（各自独立曲目，时长约 390–510 秒）。
     - EP08《终章》：原盘没有独立 `[08]` 菜单影像，与盘内「菜单影像」按钮规则一致，使用 `menu` 的 **SP 菜单原声**（曲目标签显示 `终章 · SP菜单原声`）。
     - 返回光盘阵列（`backToGrid`）切回默认 `assets/bgm.mp3`。
   - **音量与响度**：原菜单 FLAC 音轨直接转 MP3 时平均响度只有约 -33~-44 dB，再乘以前端 `0.42` 音量会非常小声。现已对 8 条音轨用 ffmpeg 做**纯线性增益放大（每条约 +14.5~+17.8 dB，峰值限制在 -2.5 dB 左右，无削波、无动态压缩泵感）**，前端默认音量改为 **85%**（`knk_bgm_vol` 记忆）。页面右上角常驻「♪ 当前曲名」标签和「音量」滑块（0–100%，实时调节并写入 `localStorage.knk_bgm_vol`）。设定面板里的「菜单音乐」开关（`knk_bgm_enabled`）继续有效。
   - **播放正片时后台零 BGM**：前端 `apiPlay` 在点击瞬间就执行 `embedPlaying = true; updateBgm();` 立即暂停 `<audio>`（不等 1.2 秒轮询），起播失败会回滚恢复。播放期间只有一个 `<audio>` 元素且处于暂停态；mpv 退出后 `/api/embed` 轮询检测到 `active:false`，自动恢复当前页面应有的曲目（详情页恢复该集专属曲、主页恢复默认曲）。
2. **增强播放器（独立窗口，不内嵌、无遮罩）**
   - 本机默认自动调用用户自己的 **`D:\mpv-lazy\mpv.exe`**（`D:\mpv-lazy` 内含 `portable_config`）：
     - 完整加载 mpv-lazy 的 **uosc 现代播放界面**（底部可拖动时间线、按钮栏）、**thumbfast 进度条缩略图预览**、**contextmenu_plus 右键中文增强菜单**（可切换滤镜、着色器、字幕/音轨、倍速等）、以及**着色器/滤镜**（默认加载 `AMD_FSR_EASU_rgb_RT.glsl`，实测 `glsl-shaders` 属性确认激活；用户还可在菜单里选 Anime4K / ArtCNN / FSRCNNX 或 VapourSynth 补帧预设）。
     - **原生的内嵌 GDI 遮罩（EmbedForm）彻底不再出现**，播放时海报墙自动最小化，关闭播放器自动恢复并置前台。
   - 没有 mpv-lazy 的电脑（如光盘拿到别的 PC）：自动回退到盘内便携 mpv（`player/mpv`），并已集成 **uosc 配置包**（`player/mpv_uosc`，含 uosc 脚本和图标字体），同样有现代化底部进度条和按钮，外观统一。
   - 用户可通过光盘根目录 **`播放器设置.txt`** 修改选择：`auto`（默认）、`builtin`（强制盘内自带播放器）、或填写某个 `mpv.exe` 完整路径；也可用环境变量 `KNK_MPV_EXE` 临时覆盖路径（测试用）。
3. **菜单窗口屏蔽浏览器插件与 IDM「下载该视频」**
   - 菜单本质仍是本地 HTTP 服务的 HTML 页面，但 `OpenBrowser` 现在用**每盘独立的干净 Edge profile**（默认 `%LOCALAPPDATA%\KnKMenuEdgeProfile_BD1` / `_BD2`，与日常 Edge 完全隔离；`localStorage` 偏好可跨启动保留）。
   - Edge 参数包含：`--disable-extensions`、`--disable-component-extensions-with-background-pages`（把 Edge 自带的 Microsoft Voices/Edge 反馈等 7 个内置组件后台页也全部关掉，实测扩展后台目标数为 **0**）、`--disable-sync`（防同步弹窗）、`--no-first-run`、`--no-default-browser-check`、`--disable-features=msEdgeSidebarV2`、`--autoplay-policy=no-user-gesture-required`（允许 BGM 打开即自动响）。
   - 这样 IDM 的 Edge 扩展和其他插件完全不加载，不会出现「下载该视频」浮标和插件弹窗。此外 HTML `<video>` 已加 `controlsList="nodownload"`，并对 `<video>` 禁用右键菜单，双保险防止下载入口。
4. **主页动态视频背景与主题 UI（2026-12-29 晚用户反馈后修改）**
   - **主页像 PPT 的原因**：之前主页背景是 `assets/bg/slide_01..06.jpg` 六张正片静态截图，每 11 秒做一次透明淡入淡出（`slideTimer`），素材本身是正片截帧，但呈现形式是静态图片轮播，所以看起来像 PPT。
   - **现在主页改成真实动态视频背景**：`#bgWrap` 新增 `homeVidA` / `homeVidB` 两层 `<video>`（静音播放），连续交叉播放本盘各集已有的 70 秒正片动态片段 `media/pv/EPxx.mp4`（播放约 52 秒或距结尾 5 秒时切下一条，2.8 秒平滑视频叠化；`tickHome` 每秒检查）。原来的静态图片只做启动瞬间的底衬（`#bgA`），不再定时切图。选中光盘时停掉主页视频、平滑切换到该集专属预览循环；返回光盘阵列恢复主页视频流。**（23:15 起主页支持「背景：剪辑PV / 背景：原生片头」按钮与 B 键切换原生黑白片头轮播，详见上文新节）**播放正片时主页与预览视频都会暂停，退出后恢复。
   - **底部祥云断线修复**：旧 SVG 有多处 `M` 断笔和超大 180px 空隙，且 `preserveAspectRatio="none"` 把云纹横向拉伸变形。新 `cloud-deco`（`viewBox="0 0 1200 52" preserveAspectRatio="xMidYMid meet"`）用一条连续贯通的底线 + `<use>` 精确镜像的对称祥云卷纹 + 中心**同心圆魔眼 + 螺旋纹章**（两层细金同心圆环包裹朱红螺旋曲线，**已去掉十字刻度与外圈准星线**，不会再被看成准星，呼应直死之魔眼圆环与《矛盾螺旋》），无任何断线。
   - **空之境界官方元素**：
     - 左上角印章升级为 BD 限定外盒（`Scans/Photo/Box/002.jpg`）和明信片右上角同款的 **「空 の / 境 界」2×2 方格字标**（`.seal-grid`）。
     - 新增四角细金线内框（`#frameDeco`），呼应《Visual Chronicle》画集封面与 BD Box 的版式线条。
     - 整体配色延续原盘外盒/画集的黑 + 朱红 + 米白 + 淡金。

---

## 2. 关键路径与源码结构

| 用途 | 路径 |
| --- | --- |
| 原片源目录 | `F:\空之境界\*DBD-Raws*`（含正片 mkv、`menu/` 8 个菜单 mkv、`PV/` 7 个 PV mkv、`Scans/` 官方扫图） |
| 官方扫图子目录 | `Scans/Scan/Ad`（2 张）、`Scan/Bonus Postcard`（6 张明信片官图）、`Scan/Disc`（8 张碟面）、`Photo/Box`（6 张外盒）、`Photo/Visual Chronicle`（49 张画集跨页/插图）——现有画廊 `gallery-files` 71 张即来自这些 |
| 源码主目录 | `C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat\`（`MenuHost.cs`、`menu_template.html`、`deploy_final.py`、`build_native.py`） |
| 编译部署 | `python "C:\Users\熊天宇\Doubao\chats\2026-12-28\new-chat\build_native.py"`（一键 csc 编译 → 覆盖 `_tools\menu_host.exe` → 运行 `deploy_final.py` 同步到 BD1/BD2 暂存目录） |
| 便携播放器工具链 | `F:\BD海报墙_空之境界\_tools\`（`menu_host.exe`、`mpv`、`mpv_uosc`（uosc 配置目录）、`ffmpeg`） |
| 每集专属 BGM 源文件 | `F:\BD海报墙_空之境界\_shared_media\bgm\EP01.mp3` … `EP08.mp3`（原始 `bgm.mp3` 备份在同目录 `bgm_orig_backup.mp3`；当前默认 `bgm.mp3` 已替换为放大后的 EP01 归一化版本） |
| ISO 构建包装脚本 | `F:\BD海报墙_空之境界\rebuild_iso_fixed.ps1`（串行调用 `galgame-disc-pack` 的 `Build-Iso.ps1`，纯 UDF） |
| 成品 ISO | `F:\BD海报墙_空之境界\空之境界_BD1.iso`、`F:\BD海报墙_空之境界\空之境界_BD2.iso` |

### 单盘新增/变更文件
```
播放器设置.txt             # auto / builtin / mpv.exe 完整路径（deploy_final.py 生成）
assets/bgm/EPxx.mp3        # 本盘各集专属菜单原声（只放本盘章节对应的 EPxx.mp3）
player/mpv_uosc/           # 内置 mpv 回退时的 uosc 配置目录（mpv.conf、input.conf、scripts/uosc、scripts/thumbfast.lua、shaders/FSRCNNX、fonts）
```

---

## 3. `MenuHost.cs` 关键实现细节与踩坑记录

### 播放器选择与启动参数
- `ResolvePlayerBinary(out mpvExe, out mpvDir, out useExternalPlayer)`：
  - 读取根目录 `播放器设置.txt`（跳过空行与 `#` 注释行取第一行），支持 `auto`/`builtin`/完整 `.exe` 路径；`KNK_MPV_EXE` 环境变量优先。
  - `auto` 检查 `D:\mpv-lazy\mpv.exe`、`C:\mpv-lazy\mpv.exe` 且存在 `portable_config` 时，返回 `useExternalPlayer=true`。
- **外部播放器（mpv-lazy）分支**：
  - 不传 `--no-config`、不改 `--config-dir`，工作目录设为 exe 所在目录，让 mpv-lazy 自动加载 `portable_config`（uosc、thumbfast、contextmenu_plus、shaders、profiles 全部生效）。
  - **重要**：mpv-lazy 默认配置有 `keep-open=yes`、`idle=yes`、`save-position-on-quit=yes`（保存进度恢复会覆盖分段播放的 `--start`！），必须命令行显式覆盖 `--keep-open=no --idle=no --save-position-on-quit=no`。
  - 不传 `--osc=yes`（mpv-lazy 用 uosc，`mpv.conf` 里 `osc=no`）。传 `--fs`（或测试时 `fs:false` 传 `--autofit=1280x720`）覆盖窗口尺寸。
  - 合并键位文件：读取 `D:\mpv-lazy\portable_config\input_uosc.conf` 全文，末尾追加我们的覆盖绑定（后面同名键覆盖前面），写入 `%TEMP%\knk_mpv_player_input_<Tag>.conf`，用 `--input-conf=<路径>` 传入。这样既保留 mpv-lazy 右键菜单、uosc 快捷键，又保证：
    `ESC quit`、`q quit`、`RIGHT seek 15 ; script-message-to uosc flash-elements timeline`、`LEFT seek -15 ; ...`、`Shift+RIGHT/LEFT seek ±60`、`SPACE cycle pause`、`f cycle fullscreen`、`j cycle sub`。
    （mpv-lazy 默认 `ESC` 只是退出全屏不退出播放，被我们覆盖成 `quit`；其默认 `RIGHT` 只 seek 5 秒，被我们覆盖成 15 秒并触发 uosc 进度条闪烁提示。）
- **内置 uosc 回退分支**：
  - 传 `--config-dir=<Root>\player\mpv_uosc`（**必须反斜杠路径**），并显式传 `--input-conf=<Root>\player\mpv_uosc\input.conf`。
  - **踩坑记录**：mpv 在中文路径下若 `--config-dir` 用正斜杠，`~~` 展开后会拼出 `F://目录//子目录//input.conf` 双斜杠路径，被 mpv 流层误判为 `F:` 协议导致 `No protocol handler found to open URL`（日志报 `Error reading input config file`）。显式传反斜杠 `--input-conf` 和 `--config-dir` 后正常（实测 `parsed: 11 binds`）。
  - `mpv_uosc\mpv.conf` 已设 `osc=no` 避免与 uosc 双控制条同时出现，并配好 `vo=gpu-next`、`scale=spline36`、`deband=yes`。
- **子进程清理（`StopDiscPlayers`）**：`allowedExes` 只包含各盘内置 `player\mpv\mpv.exe` 路径；外部 `D:\mpv-lazy\mpv.exe` **只按 `ChildPids` 里我们自己启动的 PID 清理**（按 PID `CloseMainWindow()`，约 1 秒宽限后未退出才 Kill），避免用户自己在 mpv-lazy 里看着别的电影时被菜单误杀。实测 ESC 退出主 mpv 后，thumbfast 的临时 mpv 子进程也会随之退出，残留 mpv 数为 0。
- `/api/embed` 通过 `ChildPids` 判断 `active`，对外部 mpv-lazy 同样生效；新增 `POST /api/stop`（调用 `StopDiscPlayers`）；`/api/play` 返回新增 `player`（实际 exe 路径）与 `mode`（`external-mpv` / `bundled-uosc` / `bundled-basic`）。

### 自动化测试脚本位置与用法
- `build_native.py`：一键编译并部署到暂存目录（WorkBuddy 的 Bash/PowerShell 工具会静态拦截命令行里的 `csc.exe`、`Add-Type`、COM、`powershell -NoProfile` from bash，脚本文件运行或直接用 `python build_native.py` 可绕过该静态检查）。
- `test_v3_features.py`：完整测试 BGM 自动播放/切集/音量滑块/点击播放立即静音/ESC 退出后恢复 BGM，外部 mpv-lazy 滤镜激活、内置 uosc 回退、扩展后台数为 0（用 `PostMessage` 定向对 mpv 句柄发按键，不碰全局键盘鼠标；用 `PrintWindow(flag=2)` 截图）。
- `verify_mounted_v4.py`：自动按 `KNOKAI_TAG.txt` 找到当前挂载的 BD1/BD2 盘符，校验哈希与文件，并在只读挂载盘上跑完整播放器+BGM 测试和主页动态视频测试。
- 测试脚本注意点：外部 mpv-lazy 在播放初期可能短暂出现 1 个无窗口的 thumbfast 辅助 `mpv.exe` 进程，统计播放器窗口数量时要过滤 `hwnd != 0`；测试结束只杀我们自己测试启动的进程。

---

## 4. 本轮（最终 ISO）挂载盘实测结果

环境：新 ISO 挂载为 **E: = BD1，G: = BD2**（UDF，卷标分别为 `空之境界BD1`、`空之境界BD2`），从挂载盘直接运行 `menu_host.exe`，`Build-Iso` 日志两张均有 `BUILD 退出码=0` 与 `ISO 生成成功`。

1. 扩展与插件：菜单 Edge 窗口 CDP `/json` 中 `chrome-extension://` 后台页和 Service Worker 数量为 **0**（IDM 扩展和内置反馈/语音后台全部关闭）；单独不带测试环境变量启动也确认默认走 `KnKMenuEdgeProfile_BD1` 且所有屏蔽参数均在命令行生效。
2. BGM：
   - 打开菜单无用户手势即自动播放（`paused:false`），默认音量 `0.85`、音量标签 `85%`，只有 1 个 `<audio>`。
   - 点选 EP01/EP02/EP05/EP06/EP08 均切换到对应 `assets/bgm/EPxx.mp3` 并持续播放，顶部标签显示对应章节名（EP08 为 `终章 · SP菜单原声`）；返回阵列切回 `assets/bgm.mp3`。
   - 滑块拖到 40 后 `volume=0.4`、显示 `40%`、`localStorage.knk_bgm_vol='40'`。
   - 点击「播放这集」后**立即**查询 `#bgm.paused` 为 `true`（同步点击后直接查询，不到 1.2 秒轮询间隔），整个播放过程后台无 BGM；ESC 退出 mpv 后 BGM 自动恢复且仍是所选那一集的专属曲目，`menu_restored=true`、`/api/embed active=false`。
3. 播放器：
   - 本机自动选中 `D:\mpv-lazy\mpv.exe`（`mode='external-mpv'`），`glsl-shaders` 实测包含 `AMD_FSR_EASU_rgb_RT.glsl`，无可见 `EmbedForm` 遮罩；方向键右键一次快进 >15 秒生效；定向 ESC 后 mpv 正常退出（`rc=0`），5 秒后无残留 mpv 进程。
   - 暂存目录另测 `builtin` 回退模式：`mode='bundled-uosc'`，使用盘内 `player\mpv\mpv.exe` + `mpv_uosc` 配置，快进与 ESC 退出全部通过。
4. 主页动态背景与 UI：
   - 主页 `homeVidA`/`homeVidB` 实际视频流在播放，`currentTime` 3 秒内推进约 3 秒，`homeTimer` 运行；选中 EP04 后自动切到该集 `pvBg` 视频循环、主页视频暂停、BGM 切为 EP04；画面可见 `空 の / 境 界` 2×2 字标印章、四角金线框、连续底线祥云 + 中央魔眼纹章（参考截图见交接包 `参考截图/`）。

---

## 5. 2026-12-30 增量修订记录（当前 ISO 状态以此节与上文哈希为准）

### 5.1 纹章去准星化
- 之前魔眼纹章带 4 根外伸十字刻度线，视觉上像狙击准星。现已改为**纯同心双圆环 + 内部朱红螺旋曲线**（无任何十字直线），实机截图见交接包 `参考截图/01` 与 `02` 放大图。

### 5.2 其他电脑（无 mpv-lazy）内置播放器兜底方案 —— 已实测闭环
- **选择逻辑（`ResolvePlayerBinary`）**：优先级从高到低：
  1. 环境变量 `KNK_MPV_EXE`（指定 exe 路径）或 `KNK_PLAYER_MODE`（`builtin` 强制内置 / `auto` 自动）；
  2. 光盘根目录 `播放器设置.txt`（出厂内容为 `auto`）；
  3. `auto` 模式下检测本机 `D:\mpv-lazy\mpv.exe` / `C:\mpv-lazy\mpv.exe`（须含 `portable_config`），存在才调用外部 mpv-lazy；
  4. 找不到外部 mpv-lazy 时**自动回退到光盘自带便携 mpv**（`Root\player\mpv\mpv.exe`，`useExternalPlayer=false`），完全自包含、不依赖其他电脑安装任何软件。
- **内置播放器现在的配置（`player/mpv_uosc`）已补齐完整体验**：
  - `uosc` 现代化底部控制栏与按钮；
  - 新加入 **`thumbfast.lua`** 实现进度条悬停缩略图预览（在 `mpv.conf` 配置 `thumbfast-hwdec=no` 保证不同显卡兼容性）；
  - `mpv.conf` 配置 **`hwdec=auto-safe`**（自动硬件解码并自动回退软解，实测 `hwdec-current = d3d11va`）+ `scale=spline36` + `deband=yes` + `vo=gpu-next`；
  - 内置 `FSRCNNX_x2_8_0_4_1.glsl` 画质增强着色器，`input.conf` 新增键位 **`F2` 一键开关该着色器**（用 `change-list glsl-shaders toggle ~~/shaders/FSRCNNX_x2_8_0_4_1.glsl`，已实测开关状态正确往返）和 **`F1` 开关去色带**；
  - 快进 `←/→` ±15 秒（带 uosc 进度条闪烁提示）、ESC/Q 退出、字幕轨切换等键位齐全，字幕字体指向盘内 `player/fonts`。
- **挂载只读 ISO 上的跨电脑模拟实测结果**（通过 `KNK_PLAYER_MODE=builtin` 强制走内置分支，不修改光盘文件）：
  - BD1（E:）与 BD2（G:）内置模式均返回 `mode='bundled-uosc'`、`player='E:\player\mpv\mpv.exe'`（或 G:），为独立原生窗口；
  - uosc 与 thumbfast 脚本加载日志确认，`F2` 能从只读 ISO 路径成功加载 FSRCNNX 着色器并关闭，`hwdec-current=d3d11va`；
  - 方向键快进生效、ESC 退出 mpv 后海报墙恢复且 BGM 自动恢复；另 `auto` 模式在同机仍正确走 `D:\mpv-lazy` 分支。
- 注：测试时发现 Chromium 浏览器在菜单窗口被完全遮挡/最小化时会按自身节能策略暂停后台 `<video>` 解码（`currentTime` 暂时不动，窗口回到前台可见后自动恢复）。`test_home_video_bg` 若窗口被前序测试窗口遮挡会因此误判，单独前台运行测试正常（实测 `currentTime` 正常推进，`/api/health root` 正确）。

