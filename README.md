# 空之境界 BD 海报墙（Kara no Kyoukai BD Poster Wall）

本仓库包含两套方案的完整源码、菜单素材规格、构建脚本、测试脚本与交接文档（不含正片原盘与 20GB 级 ISO——GitHub 单文件上限 100MB，ISO 请在本地用脚本构建或从交接介质获取）。


## 当前最终状态（2026-12-30 双版本完整还原）

- 本地 **PC 海报墙版 + BDMV 主机版两套均已还原并存**（PC 版由 12/29 权威源码重建，BDMV 版含 FX ISO 从回收站按元数据逐字节还原，详见 `docs/README_项目交接文档_PC版.md` 第 0 节）。
- 旧状态备忘：本地仅保留 **PC 海报墙版**：`F:\BD海报墙_空之境界\`（含成品 ISO、盘目录、工具链、交接文档与交接包）与原始片源 `F:\空之境界\`；当前挂载盘 `E:`（BD1）、`G:`（BD2）均为 PC 版并已通过自检（`python tests/verify_pc.py` → FAILS=0）。
- 本地非 PC 版资源（`F:\空之境界_BDMV主机版` 整个目录、其中的 Kodi 便携版、以及 `%APPDATA%\Kodi` 缓存）已按用户要求删除。
- BDMV FX 版如需重新生成 ISO，使用本仓库 `bdmv_pipeline/` 与 `docs/` 中的说明即可完整复现；交接给下一班 AI 的本地压缩包位于 `F:\BD海报墙_空之境界\空之境界海报墙_交接包.zip`。

## 目录导航

- **`pc_version/`（主推维护版本：PC 海报墙版）**
  - `MenuHost.cs`：本地 `HttpListener` + 干净 Edge profile（禁扩展、无 IDM 弹窗）+ 原生独立 mpv（本机优先 `mpv-lazy`，其他电脑自动回退盘内 `player/mpv` + `mpv_uosc`）。
  - `menu_template.html`：海报墙前端（主页 PV 动态视频流、祥云连续云纹 + 魔眼螺旋圆环、每集专属 BGM 自动切换与音量滑块、点击播放立即静音 BGM、独立窗口播放无遮罩）。
  - `build_native.py` + `deploy_final.py`：一键 csc 编译并同步到 `F:\BD海报墙_空之境界\BD1` 与 `BD2` 暂存目录。
  - `rebuild_iso_fixed.ps1` + `tools/galgame-disc-pack`：纯 UDF 2.50 ISO 打包脚本与打包工具（脚本内默认 Doubao 技能路径若不存在，请改用仓库内 `tools/galgame-disc-pack/scripts/Build-Iso.ps1`）。
- **`bdmv_pipeline/`（标准蓝光 BDMV / HDMV 主机版源码存档）**
  - 可播放的标准蓝光结构（H.264 High@4.1 1080p23.976 + AC-3 5.1 + 简/繁/日 3 路 PGS 字幕），OpenBDAuth 生成 HDMV 菜单 + tsMuxer 2.7.0 封装 + UDF 2.50 ISO。
  - FX 版特性：主页圆碟选中放大（放大圆碟 + 金环/朱红内环 + 朱红下划线）、PV 动态背景与透明 UI 图层用 ffmpeg `overlay` 合成进菜单 `.264` 流（彻底解决纯 PV 背景遮挡 UI 的问题）。
  - 关键脚本：
    - `pipeline/make_menu_art.py`：菜单静态海报图层与按钮坐标规格。
    - `pipeline/make_ui_and_compose_bg.py`：生成透明 UI 图层（`menu_art_ui/`）并与对应集 PV 合成 30s 菜单背景流（`menu_bg/<page>.264`）。
    - `pipeline/build_disc.py`：含 `MENU_FX` 选中放大按钮位图（含 IGS ODS 65535 字节上限的 `_fit_ods_budget` 预量化与 RLE 预算自检）、背景分组、导出 ISO 与 bdsim 验证。支持 `build_and_export('bd1', out_name='BD1_OUT_FX')`。
    - `pipeline/transcode_all.py` / `make_sup_subs.py` / `prepare_static.py`：正片转码、PGS 字幕提取、静态资源准备。
  - 运行环境依赖（需自行准备，不入库）：OpenBDAuth 源码（`_tools/OpenBDAuth-src/OpenBDAuth-main`）、tsMuxeR 2.7.0、ffmpeg（NVENC 可选）、Java 非必需（HDMV 菜单不需要 JVM）。
- **`docs/`**：PC 版详细交接文档（含实现细节、踩坑记录、成品哈希）与历史交接文档；BDMV 版说明在 `bdmv_pipeline/README_主机蓝光版说明.md`。
- **`tests/`**：PC 版与挂载运行态 debug 验证、BDMV 挂载盘 bdsim + 5 场景 + ffprobe 验证、Kodi 实测脚本。
- **`screenshots/`**：FX 版在 Kodi 中实机渲染截图（PV 动态背景 + 完整 UI 图层 + 放大圆碟选中态）。

## 本地最终验证结果（FX 版）

两张 FX ISO 均已通过 bdsim（0 错误 0 警告）与 5 组遥控器场景，并在挂载盘实机验证 FAILS=0：

| 版本 | 文件 | 字节数 | SHA256 |
| --- | --- | --- | --- |
| FX BD1 | `KNK_BD1_MOVIE.iso` | 19,967,180,800 | `4c19195f131df67535a4936d9a0fc6c1452c72bbe1e34389af7b900246a16387` |
| FX BD2 | `KNK_BD2_MOVIE.iso` | 19,907,674,112 | `b4ac3f9ffb31e702ba82368199a45ef16b13feb7136352489008f06205e09155` |

PC 版成品 ISO（保留在本地 `F:\BD海报墙_空之境界\`，不在本次删除范围内）：
- BD1 `空之境界_BD1.iso`：14,664,138,752 字节，SHA256 `EFF54F6D8F727CD88224EF936B2D55CDDE909B8A3B3342118268B59B91B7C472`
- BD2 `空之境界_BD2.iso`：15,843,852,288 字节，SHA256 `130AD7D71429C538DB7C24478815AB94FF40A62BBE5ACE74AB720DBC5376306A`

## HDMV 标准蓝光菜单的硬限制（交接须知）

1. HDMV 图形按钮只有 normal / selected / activated 三套静态位图状态，没有旋转、位移插值或页面切换动画指令，PC 版的「点击旋转 360° + 放大转场」在蓝光规范（含 PS5/Xbox）上无法原生实现，只能用放大位图 + 环线下划线近似选中态。
2. PotPlayer 与 mpv 只解析播放列表/章节/音字幕轨，不渲染 HDMV IG 图形菜单；PC 上看 HDMV 菜单请用 **Kodi**（内置 libbluray），挂载 ISO 后用 `bluray://盘符%3A/`（注意 `%3A` 转义）打开。Kodi 中建议用方向键 + Enter 操作（鼠标靠近左边缘会唤出 Kodi 侧边栏拦截按键）。
