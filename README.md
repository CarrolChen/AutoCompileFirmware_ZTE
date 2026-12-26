# ZWRT 固件云编译（AutoCompileFirmware_ZTE）

[![Upstream](https://img.shields.io/badge/upstream-fxfall%2FZWRT%40next-blue)](https://github.com/fxfall/ZWRT/tree/next)
[![Build](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/build.yml?branch=main&label=Build%20ZWRT%20Firmware)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/build.yml)
[![Pages](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/pages.yml?branch=main&label=Deploy%20Pages%20Portal)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/pages.yml)
[![Downloads Portal](https://img.shields.io/badge/portal-carrolchen.github.io%2FAutoCompileFirmware__ZTE-2ea44f)](https://carrolchen.github.io/AutoCompileFirmware_ZTE/)
[![Release](https://img.shields.io/github/v/release/CarrolChen/AutoCompileFirmware_ZTE?label=latest%20release)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/releases)

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（`next` 分支）的 **GitHub Actions 云编译仓库**：按硬件能力把 7 款自持中兴 / 星网锐捷 ZX27913x 光猫与路由器拆成两份配置，由同一工作流**矩阵并发编译**，合并发布到 GitHub Releases，并提供数据内嵌的 **GitHub Pages 固件下载门户**。

> 本项目是**个人自用配置与自动化脚本**，供同样持有 ZX279131 / ZX279132 / ZX279133 平台设备的同学参考。刷机有风险，相关风险与后果请自行评估。

---

## 目录

- [1. 项目定位与能力](#1-项目定位与能力)
- [2. 整体架构与数据流](#2-整体架构与数据流)
- [3. 仓库结构](#3-仓库结构)
- [4. 快捷入口](#4-快捷入口)
- [5. 快速开始](#5-快速开始)
- [6. 工作流说明](#6-工作流说明)
- [7. 命名规范（Release / Tag / 附件）](#7-命名规范release--tag--附件)
- [8. 固件配置（configs/my_wifi.config 与 configs/my_nowifi.config）](#8-固件配置configsmy_wificonfig-与-configsmy_nowificonfig)
- [9. 机型注册表（configs/devices.json）](#9-机型注册表configsdevicesjson)
- [10. 支持的 35 款机型与适配状态](#10-支持的-35-款机型与适配状态)
- [11. 下载门户（GitHub Pages）](#11-下载门户github-pages)
- [12. 二次开发与 Fork 指南](#12-二次开发与-fork-指南)
- [13. 故障排查与已知约束](#13-故障排查与已知约束)
- [14. 安全须知](#14-安全须知)
- [15. 致谢与声明](#15-致谢与声明)

---

## 1. 项目定位与能力

| 能力 | 说明 |
| --- | --- |
| 两类配置并发编译 | 按“有 WiFi + 下联光口组（5 款）”与“无 WiFi + 无下联光口组（2 款）”拆为 `configs/my_wifi.config` / `configs/my_nowifi.config`；`build.yml` 用 `strategy.matrix` 让两组同时开始编译，不再串行等待 |
| 多机型一次编译 | 每组均使用 `CONFIG_TARGET_MULTI_PROFILE` + `CONFIG_TARGET_PER_DEVICE_ROOTFS`，本组内各机型独立生成 `sysupgrade.bin` + `initramfs.itb`，7 款实机产物合并到同一个 Release |
| 上游持续跟随 | `sync.yml` 每 4 小时比对 `fxfall/ZWRT@next` 最新提交与最近 Release 内的短 SHA，有更新才触发一次 `build.yml`；`prepare` job 锁定同一上游 SHA / Tag，矩阵各 job 使用同一提交 |
| 构建加速 | ccache（`CCACHE_COMPILERCHECK=content`、每组上限 3 GB）与 `zwrt/dl` 源码缓存，按矩阵配置隔离缓存 key（`zwrt-cache-v3-wifi-*` / `zwrt-cache-v3-nowifi-*`），并发构建互不踩踏 |
| 固件可定制 | 追加第三方 feeds、本地单包主题仓库、菜单冲突修补、包名强校验；两组关键前端包校验列表不同，WiFi / FTTR 专属包只在有 WiFi 组校验 |
| 可追溯发布 | 同一上游提交只对应一个 Release，Tag 内嵌上游短 SHA；`profiles.json` 合并两组机型，`sha256sums` 在合并后统一重算 |
| 可视化门户 | 纯标准库 Python 生成静态站，内嵌数据，展示构建状态、35 款机型对照表、7 款实机下载按钮、两组全量 kmods 归档、刷机指南、Release 历史与全量附件浏览器 |

---

## 2. 整体架构与数据流

```mermaid
flowchart LR
    UP["fxfall/ZWRT@next"] -->|"sync.yml 每 4h 比对<br/>（SHA 变化才触发）"| B0["build.yml · prepare<br/>锁定上游 SHA / Tag"]
    B0 -->|"strategy.matrix 同时启动"| BW["并发编译 wifi<br/>configs/my_wifi.config（5 款）"]
    B0 -->|"strategy.matrix 同时启动"| BN["并发编译 nowifi<br/>configs/my_nowifi.config（2 款）"]
    BW -->|"upload-artifact<br/>build-wifi"| PUB["build.yml · publish<br/>合并 profiles.json / 重算 sha256sums"]
    BN -->|"upload-artifact<br/>build-nowifi"| PUB
    PUB -->|"发布附件（carrolchen- 前缀）"| REL["GitHub Releases<br/>Tag: zwrt-YYYYMMDD-短SHA"]
    REL -->|"workflow_run 成功后触发"| P["pages.yml<br/>Deploy Pages Portal"]
    DEV["configs/devices.json<br/>35 款机型注册表"] --> P
    P -->|"python scripts/build_pages_site.py"| SITE["site/index.html<br/>site/releases.json"]
    SITE -->|"actions/deploy-pages"| GH["GitHub Pages<br/>carrolchen.github.io/AutoCompileFirmware_ZTE"]
    REL -.->|"Releases API 实时读取"| P
    UP -.->|"Commits API 实时比对"| P
```

核心原则：**所有对外可见的命名规则集中在一个适配器里**。`scripts/build_pages_site.py` 顶部的 `TAG_RE` / `ASSET_RE` / `SOURCE_RE` / `CONFIG_RE` 是 Tag 与附件文件名的唯一解析入口；后续若调整命名，只改正则即可，页面与数据层不受影响。

---

## 3. 仓库结构

```text
AutoCompileFirmware_ZTE/
├── .github/
│   └── workflows/
│       ├── build.yml          # Build ZWRT Firmware：prepare → 矩阵并发编译 → publish 合并发布（Beta V3.0）
│       ├── sync.yml           # Sync ZWRT Source：每 4h 检查上游，有更新才触发一次 build.yml（Beta V1.5）
│       └── pages.yml          # Deploy Pages Portal：生成并部署下载门户
├── configs/
│   ├── my_wifi.config         # 有 WiFi + 下联光口组（5 款实机 profile，211 条 CONFIG_PACKAGE_* 选择）
│   ├── my_nowifi.config       # 无 WiFi + 无下联光口组（2 款实机 profile，196 条 CONFIG_PACKAGE_* 选择）
│   └── devices.json           # 机型注册表：35 款机型元数据 + 7 款实机标记
├── scripts/
│   ├── build_pages_site.py    # 门户生成器（纯标准库，产出 index.html / releases.json / .nojekyll）
│   └── portal_assets/
│       ├── __init__.py
│       ├── template.py        # HTML 外壳与 <script> 注入
│       ├── css.py             # 浅色 / 深色主题变量与组件样式
│       ├── body.py            # 页面 HTML 骨架（状态卡 / 机型表 / 指南 / 历史）
│       └── js.py              # 前端逻辑（渲染、筛选、指南切换、主题、远端刷新）
└── README.md
```

> 原单一配置文件 `configs/my.config` 已在 Beta V3.0 拆分为上述两份并按能力分组维护；旧 Release 正文里的 `configs/my.config` 链接属于历史记录。

---

## 4. 快捷入口

| 入口 | 地址 |
| --- | --- |
| 固件下载门户 | <https://carrolchen.github.io/AutoCompileFirmware_ZTE/> |
| 仓库 Releases | <https://github.com/CarrolChen/AutoCompileFirmware_ZTE/releases> |
| Actions 构建记录 | <https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions> |
| 姊妹站 · U-Boot 引导中心 | <https://carrolchen.github.io/AutoCompileUboot_ZTE/>（仓库：[AutoCompileUboot_ZTE](https://github.com/CarrolChen/AutoCompileUboot_ZTE)） |
| 上游固件仓库 | <https://github.com/fxfall/ZWRT>（`next` 分支） |
| 上游刷机文档 | <https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md> |
| 上游 U-Boot 仓库 | <https://github.com/fxfall/zwrt-uboot> |

---

## 5. 快速开始

### 5.1 只想下载固件

1. 打开下载门户，在「固件下载」表中找到自己的机型（带 **★ 我的实机** 徽章的 7 款才提供下载按钮）。
2. 下载 `...-squashfs-sysupgrade.bin`（写闪存的正式升级包）与/或 `...-initramfs.itb`（TTL / TFTP 内存引导包）。
3. 下载 `sha256sums` 校验完整性：`sha256sum -c sha256sums --ignore-missing`（Windows 可用 `certutil -hashfile <文件> SHA256` 手动比对）。
4. **首次刷入前请先读上游刷机文档**，按机型对应教程完成备份后再动手。

### 5.2 手动触发一次编译（维护者）

1. 进入 **Actions → Build ZWRT Firmware → Run workflow**。
2. 填写参数（均有默认值，直接运行即可）：

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `enable_ccache` | boolean | `true` | 启用 ccache + `dl` 缓存加速（两组缓存独立）；首次建缓存，后续大幅提速 |
| `all_kmods` | boolean | `true` | 为两组分别打包全量内核模块为 `carrolchen-wifi-kmods-packages.tar.zst` 与 `carrolchen-nowifi-kmods-packages.tar.zst`。**默认开启**：随每次编译产出并进入下载门户；需关闭时可在单次手动触发时取消勾选。全量编译耗时与磁盘占用明显高于常规构建 |

3. 工作流会自动依次执行 `prepare` → **`wifi` / `nowifi` 两个矩阵任务并发编译** → `publish 合并发布`，无需再手动选择配置文件。
4. 两组全部成功后发布 Release，并自动触发 `pages.yml` 重建下载门户；若任意一组失败，`publish` 不会发布半成品，另一组仍会继续跑完以便查看完整日志（`fail-fast: false`）。

### 5.3 定时同步上游

`sync.yml` 已按 `cron: "0 */4 * * *"`（UTC，即北京时间 00/04/08/12/16/20 点）自动运行，无需人工干预；也可以在 Actions 页手动触发一次检查。检测到上游 `next` 分支有新提交时，只调用一次 `build.yml`，由 `build.yml` 的矩阵并发启动两组编译。

---

## 6. 工作流说明

### 6.1 `build.yml` — Build ZWRT Firmware（Beta V3.0）

- **触发方式**：仅 `workflow_dispatch`（手动）与 `workflow_call`（被 `sync.yml` 调用）。普通 `push` 不会触发编译。
- **并发控制**：工作流级 `concurrency.group = zwrt-firmware-build`，`cancel-in-progress: false`，同一时刻只跑一套编译，后来的触发排队等待，避免两组矩阵撞车。
- **权限**：`contents: write`。
- **Job 结构**：

| Job | 作用 |
| --- | --- |
| `prepare` | `git ls-remote` 读取 `fxfall/ZWRT@next` 最新完整 SHA，生成 7 位短 SHA 与 `tag=zwrt-<北京时间 YYYYMMDD>-<短SHA>`，作为工作流 `outputs` 供矩阵与发布使用 |
| `build`（矩阵） | `fail-fast: false`，同时启动 `wifi` 与 `nowifi` 两个任务：分别检出同一上游 SHA、准备 feeds、应用各自 `.config`、编译并上传 `build-wifi` / `build-nowifi` artifact |
| `publish` | 下载两组 artifact，合并 `profiles.json`，按配置类前缀拷贝共享附件，统一重算 `sha256sums`，校验 7 款机型产物齐全后发布同一个 Release |

- **矩阵配置**：

| `id` | 展示名 | 配置文件 | 机型 | 额外关键包校验 |
| --- | --- | --- | --- | --- |
| `wifi` | 有 WiFi + 下联光口组（5 款） | `configs/my_wifi.config` | `zte_g7615` / `zte_g7615av5` / `zte_g7615v2` / `zte_g7715v5` / `zte_f7615tv3` | `luci-app-zmesh`、`luci-app-zte-fttr` |
| `nowifi` | 无 WiFi + 无下联光口组（2 款） | `configs/my_nowifi.config` | `star_sg350h` / `zte_f7005mv3` | 无（WiFi / FTTR 包已剔除） |

- **`build` job 主要步骤**：

| 步骤 | 作用 |
| --- | --- |
| Checkout config repo | 检出本仓库的 `configs/` 等文件 |
| Free disk space / Install build dependencies | 清理预装大目录并安装 OpenWrt 编译依赖（含 `ccache`、`zstd`、`squashfs-tools` 等） |
| Clone fxfall/ZWRT (next @ pinned commit) | 按 `prepare` 输出的完整 SHA 浅抓取并 `checkout --detach`；校验实际 `HEAD` 与锁定 SHA 一致（失败时回退浅克隆 `next` 并再次校验），两份矩阵使用同一提交 |
| Restore ccache & dl cache | 恢复 `zwrt/.ccache` 与 `zwrt/dl`；key 为 `zwrt-cache-v3-<wifi\|nowifi>-<上游短SHA>-<run_id>`，恢复前缀按配置类隔离 |
| Add custom feeds / plugins | 追加 feeds：`vantage`、`maofan`、`kenzok8`、`small`；单包主题仓库 `luci-theme-smartisan`、`luci-theme-lusion` 浅克隆到 `package/custom/` 作为本地包 |
| Update & install feeds | `feeds update -a`；用 [stackia/rtp2httpd](https://github.com/stackia/rtp2httpd) 最新 release 原地覆盖 ZWRT 内置的 `rtp2httpd` 与 `luci-app-rtp2httpd`；删除 `small` 源中重名的 `openwrt-natmap` / `luci-app-natmap` |
| Patch LuCI menu conflict | 将 Vantage 仪表盘从 `admin/dashboard` 迁移到 `admin/status/vantage`，保留 Maofan 为首页，两者共存 |
| Apply .config | 复制本矩阵对应的配置文件，按参数追加 `CONFIG_DEVEL=y` / `CONFIG_CCACHE=y` / `CONFIG_ALL_KMODS=y`（`all_kmods` 默认 `true`），执行 `make defconfig` 并做冲突与关键包检查 |
| Download sources | `make download -j$(nproc)`，清理 `dl/` 顶层小于 1 KB 的异常文件 |
| Build firmware | `make -j$(nproc)`，失败时回退 `make -j1 V=s` 输出详细日志；输出 ccache 命中统计 |
| Collect artifacts | 收集 `zwrt/bin/targets/zte/zx279133` 顶层产物到 `release/`；`all_kmods=true` 时把 `packages/` 打包为 kmods 归档（小于 1 MB 直接判失败）；把 `zwrt-*` 改名为 `carrolchen-*`；把共享 `rootfs.cpio.gz`、`.manifest`、`config/feeds/version.buildinfo` 与 kmods 归档加上 `carrolchen-<wifi\|nowifi>-` 前缀；`profiles.json` 保留待合并，`sha256sums` 留待 `publish` 统一重算 |
| Upload build artifacts | 以 `build-wifi` / `build-nowifi` 名称上传 `release/*`，供 `publish` 合并 |

- **`publish` job 合并规则**：
  1. 下载两份 artifact；除 `profiles.json` / `sha256sums` 外逐文件拷贝，若出现未预期的重名文件立即失败；
  2. 合并两份 `profiles.json` 的 `profiles` 映射，并合并 `default_packages`、取较大的 `source_date_epoch`，输出一份包含 7 款机型的 `profiles.json`；
  3. 在 `release/` 内用 `sha256sum` 对除 `sha256sums` 外的所有文件统一重算校验清单；
  4. 校验 7 款机型的 `*-squashfs-sysupgrade.bin` 与 `*-initramfs.itb` 均存在后，用 `softprops/action-gh-release@v2` 发布到 `prepare` 锁定的 Tag。

- **关键构建校验**（`Apply .config` 步骤内，任一不满足立即失败）：
  - `CONFIG_PACKAGE_firewall=y` 与 `CONFIG_PACKAGE_firewall4=y` 不可同时出现；
  - `make defconfig` 后公共关键前端包必须为 `=y`：`luci-app-package-manager`、`luci-app-rtp2httpd`、`luci-app-vantage`、`luci-app-vantage-tailscale`、`luci-app-vantage-traffic`、`luci-app-maofan`、`luci-theme-smartisan`、`luci-theme-lusion`；
  - `wifi` 组额外校验：`luci-app-zmesh`、`luci-app-zte-fttr`；`nowifi` 组不校验这两项（已从该组配置剔除）。

### 6.2 `sync.yml` — Sync ZWRT Source（Beta V1.5）

- **触发方式**：`schedule`（`0 */4 * * *`）+ `workflow_dispatch`。
- **判定逻辑**：
  1. `git ls-remote https://github.com/fxfall/ZWRT.git refs/heads/next` 读取上游最新 SHA；
  2. 读取本仓库 `releases/latest` 的 `tag_name`；
  3. 若尚无 Release，或最新 Tag 不以 `-<上游短SHA>` 结尾，则 `changed=true`，调用一次 `build.yml`（`enable_ccache: true`、`all_kmods: true`）；否则跳过；
  4. `build.yml` 内部的 `strategy.matrix` 会**同时启动** `wifi` 与 `nowifi` 两个编译 job，而非等待一个机型 / 一组编完再编下一组。
- **权限**：`contents: write`、`actions: read`。

### 6.3 `pages.yml` — Deploy Pages Portal

- **触发方式**：
  - `workflow_run`：`Build ZWRT Firmware` 成功结束后自动重建；
  - `push` 到 `main` 且改动以下任一文件：`configs/devices.json`、`scripts/build_pages_site.py`、`scripts/portal_assets/**`、`.github/workflows/pages.yml`；
  - `workflow_dispatch` 手动触发。
- **步骤**：Checkout → Setup Python 3.12 → `actions/configure-pages@v5` → 运行生成器 → `actions/upload-pages-artifact@v3` → `actions/deploy-pages@v4`。
- **权限与并发**：`contents: read`、`pages: write`、`id-token: write`；并发组 `pages`，`cancel-in-progress: false`。
- **首次启用前置条件**：仓库 **Settings → Pages → Build and deployment → Source** 必须手动设为 **GitHub Actions**。`GITHUB_TOKEN` 无权自动开启 Pages（`configure-pages` 的 `enablement: true` 会报 `Resource not accessible by integration`），这一步每个新 Fork / 新仓库都需人工设置一次。

---

## 7. 命名规范（Release / Tag / 附件）

### 7.1 Release Tag（固定不变）

```text
zwrt-<YYYYMMDD>-<上游短SHA>
例：zwrt-20261225-f12059a
```

| 字段 | 含义 |
| --- | --- |
| `zwrt-` 前缀 | 固定前缀，标识上游 ZWRT；**不随附件前缀调整而改变** |
| `YYYYMMDD` | `prepare` job 读取上游提交时的**北京时间日期**（不是 Release 发布时间） |
| 短 SHA | 当次两组编译共同使用的上游提交 7 位短 SHA，与 Release 正文 `- Source:` 一致 |

- Release 名称：`ZWRT <tag>`。
- Release 正文模板：
  ```markdown
  - Source: `fxfall/ZWRT@next` (`<完整 SHA>`)
  - Config: `configs/my_wifi.config`（有 WiFi + 下联光口组：...）
  - Config: `configs/my_nowifi.config`（无 WiFi + 无下联光口组：...）
  - Build: 两组配置矩阵并发编译，由 `publish` job 合并为同一个 Release
  ```
- 解析正则（`scripts/build_pages_site.py` 顶部）：`TAG_RE = ^zwrt-(?P<date>\d{8})-(?P<sha>[0-9a-fA-F]{7,40})$`。

### 7.2 附件文件名（2026-12-26 起为 `carrolchen-` 前缀）

自 **Beta V2.3** 起，`Collect artifacts` 步骤把 OpenWrt 原生 `zwrt-*` 发布附件统一改名为 `carrolchen-*`；自 **Beta V3.0** 起，两类配置并发生成的共享附件再加 `<wifi|nowifi>` 类前缀，避免合并冲突。**固件内部版本标识（`VERSION_DIST=ZWRT`）不变**，仅改发布附件的文件名。

| 附件 | 范围 | 说明 |
| --- | --- | --- |
| `carrolchen-zte-zx27913x-<slug>-squashfs-sysupgrade.bin` | 按机型 | 写闪存的正式升级包（squashfs rootfs + 内核） |
| `carrolchen-zte-zx27913x-<slug>-initramfs.itb` | 按机型 | 内存引导包：TTL / TFTP 加载运行，不写闪存，断电即复原 |
| `carrolchen-wifi-zte-zx279133-rootfs.cpio.gz` / `carrolchen-nowifi-zte-zx279133-rootfs.cpio.gz` | 按配置类共享 | 两组各自的 rootfs 归档 |
| `carrolchen-wifi-zte-zx279133.manifest` / `carrolchen-nowifi-zte-zx279133.manifest` | 按配置类共享 | 两组各自安装的软件包与版本清单 |
| `carrolchen-wifi-kmods-packages.tar.zst` / `carrolchen-nowifi-kmods-packages.tar.zst` | 按配置类共享 | 两组各自的全量 kmods 归档（`all_kmods=true` 时产出）；解压后为 `packages/` 目录，含本次构建全部 `kmod-*` `.ipk`；其 SHA256 已包含在最终 `sha256sums` 中 |
| `carrolchen-wifi-config.buildinfo` / `carrolchen-wifi-feeds.buildinfo` / `carrolchen-wifi-version.buildinfo`（`nowifi` 同理） | 按配置类共享 | 两组各自的配置摘要、feeds 版本与版本标识 |
| `profiles.json` | 合并共享 | 两组机型 profile / 镜像元数据合并后的单文件（文件名不变） |
| `sha256sums` | 合并共享 | `publish` job 对最终全部附件统一重算的 SHA256 清单（无扩展名，文件名不变） |

- **历史兼容**：2026-12-26 之前的旧 Release 附件仍为 `zwrt-` 前缀且没有类前缀，不做追溯改名；门户 `ASSET_RE` 同时兼容 `zwrt-` / `carrolchen-` 两种前缀，`classify_shared()` 依据 `-rootfs.`、`.manifest`、`.buildinfo`、`kmods` / `.tar.zst` 等特征识别新文件名。
- 各机型 SoC 前缀以实际产物为准（例如 `zte_g7615` 的产物前缀为 `carrolchen-zte-zx279132-zte_g7615-…`，其余实机多为 `carrolchen-zte-zx279133-…`）。
- Kmods 归档由 `packages/` 目录打包，两组均开启 `all_kmods` 时各自产出一份；它们在门户「共享附件」与「全量文件浏览器」中按 `kmods` 分类展示，文件名前缀可直接区分组别。

---

## 8. 固件配置（configs/my_wifi.config 与 configs/my_nowifi.config）

- **当前版本**：两份配置均为 Beta V3.0（2026-12-26），由原 `configs/my.config` 拆分而来。
- **目标平台**：两份均为 `CONFIG_TARGET_zte=y`、`CONFIG_TARGET_zte_zx279133=y`，开启 `CONFIG_TARGET_MULTI_PROFILE=y` 与 `CONFIG_TARGET_PER_DEVICE_ROOTFS=y`。
- **分组原则**：按实机是否具备 WiFi / 下联光口（FTTR 下行光口）拆分；基础插件尽量共用，仅 WiFi、FTTR 下联光口相关插件与语言包按组取舍。

| 配置文件 | 分组 | 编译机型（实机 profile） | 数量 | 插件策略 |
| --- | --- | --- | --- | --- |
| `configs/my_wifi.config` | 有 WiFi + 下联光口组 | `zte_g7615`（G7615 V1）、`zte_g7615av5`、`zte_g7615v2`、`zte_g7715v5`、`zte_f7615tv3` | 5 款 | 保留全部基础插件与 WiFi / FTTR 插件（`luci-app-dawn`、`luci-app-wifihistory`、`luci-app-wifischedule`、`wifischedule`、`luci-app-ledtrig-rssi`、`rssileds`、`wifi-scripts`、`luci-app-vantage-aps`、`luci-app-zmesh`、`luci-app-zte-fttr`、`zte-fttrd` 及对应中文语言包）；共 211 条 `CONFIG_PACKAGE_*` 选择 |
| `configs/my_nowifi.config` | 无 WiFi + 无下联光口组 | `star_sg350h`、`zte_f7005mv3` | 2 款 | 共用路由、PON 管理、IPTV、USB、VPN、监控等基础插件；剔除上述 11 类 WiFi / FTTR 用户态包及 4 个中文语言包（合计 15 条 `CONFIG_PACKAGE_*`），共 196 条选择 |

- **机型归属说明**：
  - `zte_g7615`（G7615 V1）按实机硬件具备 **WiFi + 下联光口**，明确归入 `my_wifi.config`；该组配置层显式保留 `zte-fttrd` / `luci-app-zte-fttr`，不依赖上游 profile 的 `DEVICE_PACKAGES` 是否自动附加；
  - `zte_f7615tv3` 为 WiFi 机型，随 `my_wifi.config` 编译（不落入“无 WiFi”组）；
  - `star_sg350h`、`zte_f7005mv3` 为无 WiFi、无下联光口机型，归入 `my_nowifi.config`。
- **无 WiFi 组明确移除的包**：`luci-app-dawn`、`luci-app-wifihistory`、`luci-app-wifischedule`、`wifischedule`、`luci-app-ledtrig-rssi`、`rssileds`、`wifi-scripts`、`luci-app-vantage-aps`、`luci-app-zmesh`、`luci-app-zte-fttr`、`zte-fttrd`，以及 `luci-i18n-vantage-aps-zh-cn`、`luci-i18n-wifihistory-zh-cn`、`luci-i18n-wifischedule-zh-cn`、`luci-i18n-zmesh-zh-cn`。
- **配置要点**：
  - `CONFIG_DEVEL=y` 与 `CONFIG_CCACHE=y` 必须成对出现；工作流在 `enable_ccache=true` 时还会自动追加；
  - 全量 kmod 能力依赖（两份均保留）：`CONFIG_DRIVER_11AC_SUPPORT=y`、`CONFIG_DRIVER_11AX_SUPPORT=y`、`CONFIG_DRIVER_11BE_SUPPORT=y`、`CONFIG_USE_RFKILL=y`、`CONFIG_KERNEL_XDP_SOCKETS=y`（`CONFIG_ALL_KMODS=y` 由工作流按 `all_kmods` 参数注入）；
  - 包名与 ZWRT 当前源码对齐（如 `luci-app-zmesh`、`luci-app-package-manager`），清理了失效包名；
  - 主题与仪表盘依赖的第三方源在 `build.yml` 中准备（见 [6.1](#61-buildyml--build-zwrt-firmwarebeta-v30)），因此单独把配置文件拿到原生 OpenWrt 编译会缺少对应包。
- **调整分组 / 增删插件**：两份配置各自维护 `CONFIG_TARGET_DEVICE_...` 与包选择；改动后确保同一机型只出现在一份配置中，并同步检查 `build.yml` 中矩阵的 `extra_critical_pkgs` 是否仍匹配（例如从 `wifi` 组移除 FTTR 插件后，应同步去掉 `luci-app-zte-fttr` 的强制校验）。

---

## 9. 机型注册表（configs/devices.json）

门户数据源之一，`schema: 1`，共 **35 款** ZWRT 支持机型，数据整理自上游 [fxfall/ZWRT README](https://github.com/fxfall/ZWRT/blob/next/README.md)「支持机型与适配状态」及维护者个人实机档案。

```jsonc
{
  "schema": 1,
  "maintainer": "CarrolChen",
  "source": "https://github.com/fxfall/ZWRT (next 分支 README「支持机型与适配状态」)",
  "owned_title": "我的实机 · 已持有",
  "unowned_title": "未持有 · 未实机验证",
  "devices": [
    {
      "slug": "star_sg350h",              // OpenWrt profile 名（与固件附件中的 <slug> 对应）
      "name": "星网锐捷 STAR SG350H",     // 展示名
      "alias": "兼容 SG351 / SG350 v1.1", // 别名 / 兼容型号说明
      "soc": "zx279133",                  // SoC（zx279128 / zx279131 / zx279132 / zx279133）
      "cores": "双核",
      "hw": "512M / 256M NAND",           // 内存 / 闪存与闪存类型
      "category": "pon-nowifi",           // pon-nowifi / pon-wifi / pon-zx279131 / router
      "wifi_label": "",                   // Wi-Fi 芯片与制式（无则留空）
      "upstream_status": "verified",      // verified / partial / testing / ram_only
      "upstream_status_label": "已验证",
      "upstream_note": "上游实测结论摘要",
      "upstream_artifacts": "sysupgrade.bin + initramfs.itb",
      "doc_title": "TTL 刷机教程",
      "doc_path": "docs/flashing/ttl-flash-sg350h.md", // 相对 fxfall/ZWRT 仓库的文档路径
      "owned": true,                      // 是否为维护者持有的实机
      "owned_note": "我的实机档案：…"       // 实机备注（仅 owned=true 时展示）
    }
  ]
}
```

**上游适配状态口径**（沿用 `fxfall/ZWRT` README）：

| 值 | 展示 | 含义 |
| --- | --- | --- |
| `verified` | 🟢 上游已验证 | 上游社区真机验证通过，主要功能可用 |
| `partial` | 🟡 上游部分可用 | 可启动 / 部分功能可用，存在已知待修复项 |
| `testing` | 🔵 上游测试中 | 已有镜像与教程，仍在测试完善 |
| `ram_only` | 🧪 上游仅内存版 | 仅提供 `initramfs.itb` 内存启动，尚未放开写闪存 |

**实机持有口径**：`owned: true` 表示维护者实际持有该机型（当前 7 款），门户会显示「★ 我的实机」与「✓ 已实机（持有）」徽章；其余 28 款标注「未持有 · 未实机验证」，**仅展示上游适配状态与刷机文档，本仓库不为其产出构建产物**。

---

## 10. 支持的 35 款机型与适配状态

> 说明：★ = 维护者持有实机（本仓库已编译，门户提供下载按钮）；其余机型仅收录上游适配状态与文档链接。文档路径相对 [fxfall/ZWRT@next](https://github.com/fxfall/ZWRT/tree/next)。

### 10.1 我的实机（7 款，已编译）

| 机型 | Profile (`slug`) | 编译分组 | SoC | 上游适配 | 实机备注 | 上游刷机文档 |
| --- | --- | --- | --- | --- | --- | --- |
| ★ 星网锐捷 STAR SG350H | `star_sg350h` | 无 WiFi + 无下联光口 | zx279133 | 🟢 已验证 | 已刷 ZWRT + zwrt-uboot，完成 SSH 只读备份与 WebUI 验收 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sg350h.md) |
| ★ 中兴 ZXHN F7005MV3 | `zte_f7005mv3` | 无 WiFi + 无下联光口 | zx279133 | 🟢 已验证 | 移动版，未拆封 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-f7005mv3.md) |
| ★ 中兴 ZXHN F7615TV3 | `zte_f7615tv3` | 有 WiFi + 下联光口 | zx279133 | 🔵 测试中 | 电信版 1 台（原厂未拆封） | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| ★ 中兴 ZXHN G7615 | `zte_g7615` | 有 WiFi + 下联光口 | zx279132 | 🔵 测试中 | 电信 10 台 + 联通 3 台（ZX279132 四核，有 WiFi + 下联光口） | [TTL 与引导教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7615.md) |
| ★ 中兴 ZXHN G7615AV5 | `zte_g7615av5` | 有 WiFi + 下联光口 | zx279133 | 🟢 已验证 | 移动 FTTR 版 6 台 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7615av5.md) |
| ★ 中兴 ZXHN G7615V2 | `zte_g7615v2` | 有 WiFi + 下联光口 | zx279133 | 🔵 测试中 | 电信 9 台 + 联通 1 台 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7615v2.md) |
| ★ 中兴 ZXHN G7715V5 | `zte_g7715v5` | 有 WiFi + 下联光口 | zx279133 | 🟡 部分可用 | 移动 3 台 + 联通 1 台（Wi-Fi 7 QCN9224） | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7715v5.md) |

### 10.2 未持有 · 未实机验证（28 款）

| 机型 | Profile (`slug`) | SoC | 上游适配 | 上游刷机文档 |
| --- | --- | --- | --- | --- |
| 中移铁通 CMDC HX5-9saLite | `cmdc_hx5-9salite` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-hx5-9salite.md) |
| 中国移动 CMDC HX5-FM1Pro | `cmdc_hx5-fm1pro` | zx279132 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7615.md) |
| 创维 Skyworth SK-D840L | `skyworth_sk-d840l` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sk-d840l.md) |
| 创维 Skyworth SK-D840N | `skyworth_sk-d840n` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sk-d840n.md) |
| 创维 Skyworth SK-D847N | `skyworth_sk-d847n` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sk-d847n.md) |
| 星网锐捷 STAR SG651H | `star_sg651h` | zx279133 | 🟢 已验证 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN F7005TV3 | `zte_f7005tv3` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-f7005tv3.md) |
| 中兴 ZXHN F7615MV3 | `zte_f7615mv3` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-f7615mv3.md) |
| 中兴 ZXHN F7615MV30 | `zte_f7615mv30` | zx279133 | 🟢 已验证 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN G7615A | `zte_g7615a` | zx279132 | 🟢 已验证 | [Syzygy 刷机说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-g7615.md) |
| 中兴 ZXSLC SR1010 | `zte_zxslc-sr1010` | zx279133 | 🟢 已验证 | [双分区直刷教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sr1010.md) |
| 中兴 ZXSLC SR1010 Max | `zte_zxslc-sr1010-max` | zx279133 | 🟢 已验证 | [单槽扩容刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sr1010.md) |
| 中移铁通 CMDC DCMG150 | `cmdc_dcmg150` | zx279133 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-dcmg150.md) |
| 中兴 ZXHN F7015TV3 | `zte_f7015tv3` | zx279133 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN HX5-FM1Pro | `zte_hx5_fm1pro` | zx279132 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN Z500（电信定制版） | `zte_zxhn-z500` | zx279128 | 🟡 部分可用 | [TTL/TFTP 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-zxhn-z500.md) |
| 中兴 问天 BE7200 MAX（ZXSLC SR7420） | `zte_zxslc-sr7420` | zx279133 | 🟡 部分可用 | [命令行首刷教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sr7420.md) |
| 创维 Skyworth SK-D841N | `skyworth_sk-d841n` | zx279133 | 🔵 测试中 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 创维 Skyworth SK-D849L | `skyworth_sk-d849l` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sk-d849l.md) |
| 创维 Skyworth SK-D849N CU | `skyworth_sk-d849n-cu` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-sk-d849n-cu.md) |
| 中兴 ZXHN F7015MV3 | `zte_f7015mv3` | zx279133 | 🔵 测试中 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN F7015UV3b | `zte_f7015uv3b` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-f7015uv3b.md) |
| 中兴 ZXHN F7615UV3b | `zte_f7615uv3b` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-f7615uv3b.md) |
| 中国移动 FXM6000（繁星 FTTR） | `cmcc_fxm6000` | zx279133 | 🧪 仅内存版 | [调试与刷机说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/ttl-flash-fxm6000.md) |
| 锐捷 Ruijie T60G | `ruijie_t60g` | zx279131 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 星网锐捷 STAR SG659HZ | `star_sg659hz` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXEN G100S/G100P-17N3 | `zte_g100s-17n3` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |
| 中兴 ZXHN G7611V2 | `zte_g7611v2` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md) |

**统计**：共 35 款（zx279133 × 29、zx279132 × 4、zx279131 × 1、zx279128 × 1）；上游状态：已验证 15、部分可用 6、测试中 9、仅内存版 5；其中维护者实机 7 款（有 WiFi 组 5 款、无 WiFi 组 2 款）、未持有 28 款。

---

## 11. 下载门户（GitHub Pages）

- **线上地址**：<https://carrolchen.github.io/AutoCompileFirmware_ZTE/>
- **技术形态**：纯 Python 标准库生成器 + 单文件静态 HTML（数据内嵌于 `window.INITIAL_DATA`，同时输出 `releases.json` 供前端刷新 / 二次消费），零前端构建链、零第三方依赖。
- **页面模块**：
  1. **构建状态卡**：最新 Release 的上游提交、实时比对的 `fxfall/ZWRT@next` 最新提交、本仓库最新 Release 摘要；
  2. **固件下载表**：35 款机型全表，支持标签筛选（全部 / ★ 我的实机 / 上游已验证 / 按 SoC）与关键词搜索；7 款实机带 `sysupgrade.bin` / `initramfs.itb` 下载按钮；
  3. **共享附件（校验 / 元数据 / 全量内核模块）**：`sha256sums`、合并后的 `profiles.json`、两类前缀的 `*.buildinfo`、`rootfs.cpio.gz`、`.manifest` 与 `carrolchen-wifi/nowifi-kmods-packages.tar.zst` 等共享附件卡片，附「复制链接」；
  4. **刷机与使用指南**：首次刷入（TTL / TFTP）、日常升级（LuCI / SSH）、文件说明与 Release 命名三个标签页；
  5. **Release 历史**：Tag、上游提交、Tag 日期、附件数、已构建机型、北京时间发布时间、`sha256sums` 链接；
  6. **全量文件浏览器**：最新 Release 全部附件按类别分组并支持筛选 / 复制链接；
  7. **浅色 / 深色主题**：右上角悬浮按钮一键切换，选择持久化到 `localStorage`（key：`zwrt-portal-theme`）。
- **数据来源**：
  - `configs/devices.json`（机型与实机标记）；
  - GitHub Releases API（发布记录与附件，需 Token，工作流用 `GITHUB_TOKEN`）；
  - GitHub Commits API（`fxfall/ZWRT@next` 最新提交，用于「上游有新提交」提示与页面上的「↻ 刷新检查」）。
- **本地预览**：

```bash
# 在线生成（需要能访问 GitHub API，建议设置 GITHUB_TOKEN 避免匿名 60 次/小时限流）
python scripts/build_pages_site.py --site-dir site

# 离线模拟（使用本地抓取的 API JSON，不发起网络请求）
python scripts/build_pages_site.py \
  --devices configs/devices.json \
  --releases-json sample-releases.json \
  --upstream-commit-json sample-upstream-commit.json \
  --site-dir site

# 本地起个静态服务器查看
python -m http.server 8080 --directory site
```

- **生成器参数**：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--site-dir` | `site` | 输出目录（写入 `index.html`、`releases.json`、`.nojekyll`） |
| `--devices` | `configs/devices.json` | 机型注册表路径 |
| `--builder-repo` | `CarrolChen/AutoCompileFirmware_ZTE` | 固件云编译仓库 `owner/repo` |
| `--upstream-repo` | `fxfall/ZWRT` | 上游固件仓库 `owner/repo` |
| `--upstream-branch` | `next` | 上游分支名 |
| `--sibling-repo` | `CarrolChen/AutoCompileUboot_ZTE` | 姊妹仓库（页脚 / 导航链接） |
| `--site-url` | `https://carrolchen.github.io/AutoCompileFirmware_ZTE/` | 站点地址 |
| `--token` | 环境变量 `GITHUB_TOKEN` | GitHub Token |
| `--releases-json` | 无 | 离线模拟：读取本地 Releases API JSON |
| `--upstream-commit-json` | 无 | 离线模拟：读取本地 commit API JSON |
| `--skip-remote-upstream` | 否 | 跳过上游最新提交的实时查询 |
| `--max-releases` | `20` | Release 历史最多展示条数 |
| `--generated-at` | 当前时间 | 覆盖生成时间（ISO 8601，测试用） |

- **相关文档**：刷机前必读上游 [docs/flashing/README.md](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md)（分区方案、TTL 接线、备份清单、救砖路径）。

---

## 12. 二次开发与 Fork 指南

### 12.1 换掉实机清单 / 编自己的机型

1. 按机型能力选择并修改 `configs/my_wifi.config` 与/或 `configs/my_nowifi.config` 中的 `CONFIG_TARGET_DEVICE_...`（参考上游 [fxfall/ZWRT README](https://github.com/fxfall/ZWRT/blob/next/README.md) 的 profile 名与适配状态）；同一机型不要同时出现在两份配置中。
2. 若新增的机型有 WiFi / FTTR，请放进 `my_wifi.config`；若为无 WiFi 无下联光口的 PON 机型，放进 `my_nowifi.config` 并继续维持其精简插件列表；若新增自定义插件，确认不破坏另一组的关键包校验。
3. 若你去掉了某些主题 / 插件，请同步调整 `build.yml` 中 `Apply .config` 的公共关键包列表，以及矩阵 `extra_critical_pkgs`（`wifi` 组当前额外校验 `luci-app-zmesh luci-app-zte-fttr`），避免校验误报。
4. 在 Actions 手动运行 `Build ZWRT Firmware` 验证两组 `.config` 与产物；工作流会自动并发编译并合并发布。
5. 更新 `configs/devices.json`：修改对应机型的 `owned` 字段与 `owned_note`，必要时补充 / 调整机型条目（字段说明见 [第 9 节](#9-机型注册表configsdevicesjson)）；推送后 `pages.yml` 会自动重建门户。
6. 如果不需要门户或想换站点地址，可删除 `.github/workflows/pages.yml`，并把 `scripts/portal_assets/body.py` 中写死的按钮文案 / 指南内容改成自己的仓库信息；生成器默认值也可通过 `--builder-repo` 等参数覆盖。

### 12.2 自定义构建（说明由 build.yml 处理，不随配置文件自动生效）

- 新增第三方 feeds：在 `Add custom feeds / plugins` 步骤追加 `src-git <name> <repo>;<branch>`；注意**单包仓库**（根目录即包 Makefile）不能作为 feeds，应浅克隆到 `package/custom/<pkg>` 作为本地包。
- 替换某个内置包：参考 `rtp2httpd` 的做法，在 `feeds update -a` 后原地覆盖包目录，避免同名包重复定义。
- 调整 ccache：每组 `CCACHE_MAXSIZE` 默认 3 GB（矩阵 `ccache_maxsize` 字段）；两组缓存 key 带 `zwrt-cache-v3-<id>-` 前缀互相隔离，若超出 GitHub Actions 10 GB 缓存总额，可调小该值。
- 新增会在两组间重名的共享附件时，记得在 `Collect artifacts` 给它加 `carrolchen-${CONFIG_ID}-` 前缀，否则 `publish` 会以「并发产物出现重名文件」失败；`profiles.json` / `sha256sums` 属于 `publish` 统一处理的范围，不要自行拷贝。

### 12.3 门户站点二次开发

- 样式与文案拆分为 `scripts/portal_assets/{template,css,body,js}.py`，改完推送即触发 Pages 重建（`pages.yml` 的 `push.paths` 已包含 `scripts/portal_assets/**`）。
- 新增 / 改名附件类型时，改 `scripts/build_pages_site.py` 顶部的 `ASSET_RE`、`classify_shared()` 与 `SHARED_KINDS`，不要散落在 HTML / JS 里写死。

---

## 13. 故障排查与已知约束

| 现象 | 原因与处理 |
| --- | --- |
| `publish` 被跳过、没有新 Release | `build` 矩阵要求 `wifi` 与 `nowifi` **两组都成功**才会运行 `publish`；先到 Actions 里分别查看两组日志。`fail-fast: false` 保证一组失败时另一组仍会继续跑完，便于一次定位两边问题 |
| `publish` 报「并发产物出现重名文件」 | 两组生成了未按类前缀区分的同名共享文件；在 `Collect artifacts` 为它加上 `carrolchen-${CONFIG_ID}-` 前缀，或加入 `publish` 的合并白名单 |
| `Apply .config` 报关键包未进入 `.config` | 包名拼写与当前 ZWRT / feeds 不一致，或该包所在 feeds 未成功拉取；有 WiFi 组还会额外校验 `luci-app-zmesh` / `luci-app-zte-fttr`，若已从配置剔除请同步修改矩阵 `extra_critical_pkgs`；检查 `Add custom feeds / plugins` 与 `Update & install feeds` 日志 |
| `firewall` 与 `firewall4` 同时被选中 | `include/package-dumpinfo.mk` 的 `Default-Variant` 补丁未生效，或 `uci-firewall` 默认提供者异常；补丁目标字符串变化时需同步更新 `Patch package metadata` 步骤 |
| 全量 kmod 打包失败 / 编译失败 | `all_kmods` 默认开启且两组各自构建，已补齐 `DRIVER_11AC/11AX/11BE_SUPPORT`、`USE_RFKILL`、`KERNEL_XDP_SOCKETS` 等能力依赖，上游 `next` 也已带 `573-device-coredump` / `574-sound-modules` 与 `kmod-polynomial` 路径修正；若上游后续源码变动再次出现缺 `.ko` 的隐藏模块，可在单次手动触发时取消勾选 `all_kmods` 降级，并在日志中定位具体包名后逐项处理 |
| 并发构建磁盘 / Actions 时长翻倍 | 预期行为：`wifi` 与 `nowifi` 是独立矩阵 job，各自完整执行下载 / 编译 / 打包（all_kmods 下各自产出 kmods 归档）；这正是“两份配置同时开始而非串行等待”的代价。若只想验证流程，可先手动触发时关闭 `all_kmods` |
| 匿名调用 GitHub API 报 403 / 429 | 匿名 API 限流（60 次/小时）；本地运行生成器时设置环境变量 `GITHUB_TOKEN`，或使用 `--releases-json` / `--upstream-commit-json` 离线模拟 |
| 本地 Python `urllib` 访问 raw 偶发 SSL 超时 | 脚本已内置超时与重试；必要时重跑或改用 API JSON 离线模式 |
| 门户中旧 Release 附件还是 `zwrt-` 前缀 | 属预期：2026-12-26 之前的 Release 未追溯改名，门户 `ASSET_RE` 已兼容新旧两种前缀；新 Release 的共享附件会带 `wifi` / `nowifi` 类前缀 |
| `sync.yml` 一直跳过不编译 | 正常行为：最近 Release 的 Tag 已包含上游最新短 SHA 时不会重复编译；上游有新提交后会在下个 4 小时窗口自动触发，并一次并发启动两组矩阵编译 |
| Gitee 等镜像 / 离线环境下载卡住 | 可在下载链接前拼接代理前缀（如 `https://githubadd01.19950628.xyz/`）再试，仅建议个人网络环境使用 |

---

## 14. 安全须知

1. **TTL 只接 GND / TX / RX**（3.3V 电平），**严禁接 VCC 电源脚**。
2. 动手前务必**先完整备份原厂分区**（尤其每台机器唯一的校准分区，如 `wlan` / `parameter tags` / `usercfg`），**严禁擦写原厂校准分区**。
3. 初次从原厂系统迁移，应先通过 `initramfs.itb` 内存启动（不写闪存，断电即复原）验证，再执行 `sysupgrade`；首次写入建议加 `-n` 不保留原厂配置。
4. 刷机前请逐个确认机型对应的上游文档（分区布局、U-Boot 环境变量、是否需要 Syzygy U-Boot / zxboot-ubi 等差异巨大）。
5. 本仓库固件按 `configs/my_wifi.config`（有 WiFi + 下联光口组）与 `configs/my_nowifi.config`（无 WiFi + 无下联光口组）分别编译，可能包含第三方 feeds / 主题 / 插件，来源均在 `build.yml` 中明示；请自行评估供应链与合规风险。

---

## 15. 致谢与声明

- **上游固件**：[fxfall/ZWRT](https://github.com/fxfall/ZWRT)（`next` 分支）与 [fxfall/zwrt-uboot](https://github.com/fxfall/zwrt-uboot)，以及其刷机文档作者与所有贡献者。
- **页面风格参考**：[Nattsu39/ZWRT-builder](https://github.com/Nattsu39/ZWRT-builder)、[Nattsu39/ZWRT-uboot-builder](https://github.com/Nattsu39/ZWRT-uboot-builder)。
- **第三方 feeds / 主题**：`anothaDev/luci-theme-vantage`、`huladabang/luci-theme-maofan`、`kenzok8/openwrt-packages`、`kenzok8/small-package`、`AndroidDeals/luci-theme-smartisan`、`cheneylaw/luci-theme-lusion`、`stackia/rtp2httpd`。
- **姊妹项目**：[CarrolChen/AutoCompileUboot_ZTE](https://github.com/CarrolChen/AutoCompileUboot_ZTE)（ZWRT U-Boot 云编译与引导中心）。
- **声明**：本仓库为个人自用配置与自动化脚本的公开留档，便于同平台设备玩家参考复用；未附正式开源许可证，转载请注明来源。固件与刷机操作存在变砖、失去质保、合规等风险，使用即视为自行承担全部后果。
