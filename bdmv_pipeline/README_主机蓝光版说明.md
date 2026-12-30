# 《空之境界》主机蓝光影视盘（标准 BDMV 结构）版本说明

> 生成时间：2026-12-30。本目录为**全新独立项目目录**，原电脑海报墙项目（`F:\BD海报墙_空之境界\`）与原片源（`F:\空之境界\`）全部原样保留，未删除或覆盖任何原文件。

---

## 1. 交付文件与位置（两张均为标准 BD-25 蓝光影视盘规格）

| 盘 | ISO 镜像（推荐刻录用） | ISO 大小 | SHA256 |
| --- | --- | --- | --- |
| BD1（第 01–05 章） | `F:\空之境界_BDMV主机版\BD1_OUT\KNK_BD1_MOVIE.iso` | **19.936 GB**（19,936,444,416 字节） | `95C4DCF544E278872201EC46AA6ABDBB4BA3674D94585E2A4A447ABE61D1B5CB` |
| BD2（第 06–08 章 + 特典） | `F:\空之境界_BDMV主机版\BD2_OUT\KNK_BD2_MOVIE.iso` | **19.858 GB**（19,857,604,608 字节） | `1EE5FB1FB23B47CF7214E6EBBD1FF10AA77E132803244C5A389DB8A53B6D3FD7` |

- 两张 ISO 均小于 **20 GB**，可以刻进普通单层 **25GB BD-R / BD-RE**（容量约 25,000,000,000 字节），还有 5 GB 以上余量。
- 同目录下保留了对应的 **未封装 BDMV 文件夹**（可直接查看盘根目录结构）：
  - `F:\空之境界_BDMV主机版\BD1_OUT\`（含 `BDMV\`、`CERTIFICATE\`、`KNK_BD1_MOVIE.iso`）
  - `F:\空之境界_BDMV主机版\BD2_OUT\`（含 `BDMV\`、`CERTIFICATE\`、`KNK_BD2_MOVIE.iso`）
- 盘根目录结构为标准 BD-ROM：`BDMV\` + `CERTIFICATE\`；`BDMV\` 内含 `index.bdmv`、`MovieObject.bdmv`、`PLAYLIST`、`CLIPINF`、`STREAM`、`AUXDATA`、`BACKUP`、`META\DL`（播放器显示中文盘名）、`BDJO`、`JAR` 等。

---

## 2. 影音与菜单规格（标准蓝光规范，适配主机蓝光播放器）

- **视频编码**：1080p 23.976p，**H.264 High@4.1**（闭 GOP、8-bit `yuv420p`、BT.709 色彩参数已写入流），NVENC `h264_nvenc` 转码。标准 BD-Video（普通蓝光影视盘）规范主视频流要求 H.264（原盘 HEVC-10bit 已转码为 H.264 以符合主机普通蓝光模式规范）。
- **音频编码**：正片与 Remix 转为 **AC-3 5.1 声道 640 kbps / 48kHz**（由 FLAC 5.1 编码），特典映像（原片为双声道）转为 **AC-3 立体声 448 kbps**。BD-Video 主音轨规范采用 AC-3 / DTS / LPCM，PS5 / Xbox 蓝光模式原生解码 AC-3。
- **字幕（标准 PGS 蓝光位图字幕，内封进影片 TS 流）**：
  1. 轨道 1：**简体中文**（从原 `.zh-CN.ass` 提取 `CNsub`/`EDC` 中文对白与歌词样式，用思源宋体渲染成 PGS）；
  2. 轨道 2：**繁体中文**（由 `.zh-TW.ass` 中文样式生成）；
  3. 轨道 3：**日文**（原盘内嵌 PGS 原样复制，无重新渲染损失）。
  - 默认点「播放本篇」时自动开启第 1 轨简体中文（模拟器实测 `PG_STREAM=0x80000001`）。播放中也可按手柄/遥控器的字幕键循环切换字幕轨。

---

## 3. 菜单交互设计（沿用自定义海报墙设计语言，采用标准 HDMV 交互图形菜单）

菜单为纯蓝光标准 **HDMV（Interactive Graphics，预载图形菜单）**，不含任何 `.exe`、HTML 或 Java 程序，游戏机蓝光播放器原生支持菜单按钮和方向键导航。

1. **主页（光盘阵列海报墙）**
   - 延续暗金 + 朱红 + 米白配色、左上 `空 の / 境 界` 方格字标、圆碟盘面图阵列、底部贯通祥云线与「圆环魔眼 + 螺旋」纹章。
   - 选中圆碟下方显示亮朱红下划线（未选中为浅金细线）。
   - **主页循环播放默认菜单原声 BGM**。
2. **每集详情菜单**（主页左右方向键切光盘、按 Enter 进入对应集详情页）
   - 左侧大圆碟配双层光环，右侧集数标签、宋体大标题、英文罗马字、副标题、片长规格信息。
   - 按钮：`▶ 播放本篇 PLAY`、`▤ 分段播放 SEGMENTS`、`◀ 返回光盘阵列 BACK`。
   - **内嵌字幕行**：`简中`、`繁中`、`日文`、`关闭`——点选后该集字幕选择会记忆并在点「播放本篇」起播时生效。
   - **每个详情页播放该集专属菜单 BGM**（30 秒无缝循环原声；切回主页恢复默认曲，播放正片立即停止 BGM）。
3. **分段播放页**
   - 沿用电脑海报墙 6 段均分规则（壹–陆，显示起止时间 `mm:ss – mm:ss`），点选后通过标准蓝光播放列表章节标记（Play PL Mark）直接从对应时间点起播。
4. **BD2 特别收录菜单**
   - 主页下方有「特别收录」入口按钮，进入后可播放 **Remix（附中/日字幕轨）** 或 **特典映像**。
   - 所有影片播完后自动返回光盘海报墙主页（特典页右上小字提示写成了“返回本菜单”，以实际返回海报墙主页为准；中途也可随时按 Top Menu 回菜单）。

### 游戏机遥控器 / 手柄操作
- **PS5 / Xbox 方向键（十字键）**：移动按钮高亮（已在模型中写死上下左右邻居按钮映射，小按钮也能精准切换）。
- **Enter / X / A（确认）**：激活当前按钮（进详情、选字幕、播放本篇、分段起播）。
- **Top Menu / 菜单键**：随时弹出海报墙主页菜单（HDMV 菜单即时响应）。
- **Subtitle / 字幕键**：正片播放中按播放器快捷键切换字幕轨（或先按 Pop-up Menu 调菜单，具体按各主机蓝光 App 提示）。

---

## 4. 已完成的验证结果

1. **BD-ROM 导航模拟器（OpenBDAuth `bdsim`，依据 BD-ROM Part 3 与 libbluray 规则）**
   - 导出后的 `BDMV` 文件夹上：`explore` 全遍历测试 **0 错误、0 警告**，BD1 5 部影片全部可达，BD2 的 5 个影片节点（3 集正片 + Remix + 特典）全部可达。
   - **Windows 实际挂载 ISO 后**对挂载盘内的 `BDMV` 再次跑模拟器：两张 ISO 均以 **UDF** 文件系统正常挂载，根目录含标准 `BDMV` 和 `CERTIFICATE`，挂载后模拟器均为 `ok=True`、全部标题可达。
2. **真实遥控器按键流程模拟（`Player` 模拟 `press` 方向键与 `ok` 键）——两张盘均全部通过**
   - 放入光盘进入海报墙菜单 → 点选光盘进入详情页 → 点「播放本篇」进入正片且简体 PGS 字幕开启（轨道 1，`PG_STREAM=0x80000001`）。
   - 点「分段播放」进入分段页 → 点第 3 段「叁」→ 影片从第 3 个章节标记起播（`start_mark=2`）。
   - 在详情页点选「繁中」再点「播放本篇」→ 起播字幕变为繁中轨（`PG_STREAM=0x80000002`）。
   - 点选「关闭」再播放 → 起播字幕关闭（`PG_STREAM=0x1`）。
3. **菜单画面与字幕画面实图核验**
   - 解码了导出光盘真实的 HDMV 按钮图形和菜单背景流并叠加核验：选中下划线为实色朱红（RGB `227,75,67`），位置与文字像素对齐；返回箭头字符显示正常。
   - 抽验中文 PGS 字幕位图：思源宋体白字描边清晰（预览图见 `参考截图/`）。
4. **原电脑海报墙项目未受影响**
   - 原两张 PC 版 ISO（`F:\BD海报墙_空之境界\空之境界_BD1.iso`、`空之境界_BD2.iso`）字节大小与修改前完全一致，验证后已恢复挂载回 E:/G:。

---

## 5. 刻录到 BD-R 与在 PS5 / Xbox 上播放步骤

> 强烈建议**先用一张 BD-RE 25GB（可重复擦写蓝光碟）试刻测试**，确认你家 PS5 或 Xbox 上的蓝光播放 App 能顺畅打开菜单、播放正片、切换字幕和分段后，再正式刻 BD-R。自制未加密 BD-R 在部分主机蓝光 App 上兼容性因机型/版本而异，先测再刻最稳妥。

### 刻录步骤（用本机已装的 ImgBurn 2.5.8 + ASUS BW-12D1S-U 外置蓝光刻录机）
1. 放入 **BD-R 25GB**（或试测用 BD-RE 25GB）光盘。
2. 打开 `C:\Program Files (x86)\ImgBurn\ImgBurn.exe`。
3. 选择 **「Write image file to disc」（将映像文件写入光盘）**——**不要**用 Windows 右键“刻录到光盘”或“数据光盘”模式，那样只会把 `.iso` 当成普通文件存进数据盘，主机读不出蓝光结构。
4. **Source（源）** 选 `KNK_BD1_MOVIE.iso`（刻第二张时选 `KNK_BD2_MOVIE.iso`），Destination 选蓝光刻录机。
5. 写入速度建议选 **2x 或 4x**（低速刻录对 PS5 / Xbox 光驱读取更稳定），勾选 **Verify（写入后校验）**。
6. 刻完取出光盘，放进主机测试。

### 在主机上打开
- **PS5（带光驱的版本；Digital 数字版无内置光驱不能放光盘）**：
  - 插入刻好的 BD-R 光盘，在 PS5 主界面找到光盘图标或蓝光光盘播放器（Disc Player）应用并启动（首次放蓝光碟需联网激活一次光盘播放功能，系统会提示）。
  - 正常会加载出「空之境界」海报墙主菜单，用 DualSense 十字键移动、按 ○/✕ 确认（依系统按键设置）、按 OPTIONS/返回菜单键回菜单。
- **Xbox Series X（带光驱版）**：
  - 需先在微软商店安装官方的 **Blu-ray Player（蓝光光盘播放器）** 应用（免费官方 App），从商店或游戏库启动该 App 后读盘。
  - 注意：微软官方 Blu-ray Player 应用对家庭自制无加密 BD-R 的菜单/镜像兼容性以实测为准——如果它在主机上挑剔菜单或镜像，直接用 BD-RE 试测即可无损重测，同时原电脑海报墙版本和 UWP 播放器（VLC/Plex 走 U 盘或局域网 SMB）依然保留可用。

### 电脑端预览提醒
- Windows 自带资源管理器只负责读文件，不是蓝光播放器。电脑上看 HDMV 菜单需要用支持蓝光菜单的软件（例如 PowerDVD、Kodi/libbluray 等）；普通 **VLC 对蓝光 HDMV 菜单支持不完整**，如果只开 VLC 直点 m2ts 没有菜单属于正常现象，最终效果以 PS5 / Xbox / 蓝光播放机实测为准。

---

## 6. 管线与工具位置（方便后续重建或调整）

- 项目根目录：`F:\空之境界_BDMV主机版\`
  - `pipeline/transcode_all.py`：NVENC 并行转码 H.264 + AC-3（支持 `.done.json` 断点续跑）
  - `pipeline/prepare_static.py`：菜单 BGM AC3 循环音轨、提取原盘日文 PGS、ASS 中文样式转 SRT
  - `pipeline/make_menu_art.py`：PIL 绘制海报墙风格菜单 PNG 与按钮坐标/方向键映射 `menu_art_spec.json`
  - `pipeline/make_sup_subs.py`：中文 SRT -> PGS `.sup`（思源宋体渲染）
  - `pipeline/build_disc.py`：调用 OpenBDAuth 数据模型组装 `DiscProject` 图 → `build_export_plan` → `export_disc` 同时输出 BDMV 文件夹与 UDF 2.50 ISO → `bdsim` 模拟器与 5 组 `Player` 场景断言
  - `pipeline/run_full_build.py`：等待素材齐备后串行构建 BD1、BD2 的总控脚本
  - `BD1_OUT/simulate_report.txt`、`BD2_OUT/simulate_report.txt`：两张盘的完整模拟器报告
- 蓝光生成引擎：OpenBDAuth（开源 HDMV 菜单/BDMV/UDF 2.50 生成器），源码位于 `F:\空之境界_BDMV主机版\_tools\OpenBDAuth-src\OpenBDAuth-main\`（纯 Python 接口调用，未安装系统服务、未改动原项目）。
- 工具：`tsMuxeR.exe`（2.7.0 CLI）与现有 `F:\BD海报墙_空之境界\_tools\ffmpeg` 下的 `ffmpeg.exe`/`ffprobe.exe`（以硬链接方式挂入 OpenBDAuth 的 `tools/windows` 目录）。

---

## 7. 在电脑上查看 HDMV 海报墙菜单（Kodi 便携版，已实测）

- **PotPlayer / mpv 不渲染 HDMV 菜单**：两者可解析 BDMV/ISO 的标题、章节、音轨与字幕轨，也支持直接播 `.m2ts`，但不会渲染 HDMV 预载图形按钮（IG 叠加）与遥控器导航；本机 mpv 0.40 实测 `bluray://H:\` 只列出 16 个播放列表并把 30 秒菜单标题当普通视频播放。
- **开源可用方案：Kodi 21.3 Omega**（libbluray `bd_menu_render`；HDMV 菜单无需 Java，BD-J 才需要）。已解包为免安装便携版：`_tools\kodi\app\kodi.exe`（安装包 `_tools\kodi\kodi-21.3-Omega-x64.exe` 保留）。
- 一键启动：`F:\空之境界_BDMV主机版\启动_Kodi_蓝光菜单.bat`（只读挂载 BD1/BD2 ISO 后双击，自动选盘并打开菜单）。
- **Windows 挂载盘 URL 必须转义盘符冒号**：`bluray://H%3A/`（写 `bluray://H:/` 会被 Kodi 解析成 `bluray://H/` 而报 `failed to open H in files mode`）。
- 实测结果：Kodi 正确渲染 5 张碟海报墙主页（字标、祥云、魔眼纹章、朱红高亮条、默认 BGM 标题），方向键 / Enter 可进入正片，ESC 返回；截图 `native_test/kodi_final_menu.jpg`。Kodi 自身 OSD 中文因默认字体缺字显示方块，但 HDMV 菜单图形中的中文显示正常。
