# ZWRT 固件云编译（AutoCompileFirmware_ZTE）

[![Upstream](https://img.shields.io/badge/upstream-fxfall%2FZWRT%40master-blue)](https://github.com/fxfall/ZWRT/tree/master)
[![Build](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/build.yml?branch=main&label=Build%20ZWRT%20Firmware)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/build.yml)
[![Pages](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/pages.yml?branch=main&label=Deploy%20Pages%20Portal)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/pages.yml)
[![Downloads Portal](https://img.shields.io/badge/portal-carrolchen.github.io%2FAutoCompileFirmware__ZTE-2ea44f)](https://carrolchen.github.io/AutoCompileFirmware_ZTE/)
[![Release](https://img.shields.io/github/v/release/CarrolChen/AutoCompileFirmware_ZTE?label=latest%20release)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/releases)

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（`master` 分支）的 **GitHub Actions 云编译仓库**：按硬件能力将 7 款自持中兴 / 星网锐捷 ZX279132 / ZX279133 光猫与路由器拆成 **3 组配置**，严格按「同步检测 → 共用插件与 ImageBuilder 封装编译（`all_kmods=true`，`make defconfig` 后强制屏蔽除 MT7915/MT7916 与 G7715V5 所需 ath12k 外的全部其它 Wi-Fi 驱动）→ 3 组矩阵并发复用预编译 ipk 逐机型组装固件（不重复编包）→ 合并发布」执行，并提供数据内嵌的 **GitHub Pages 固件下载门户**（当前版本 V0.0.0.1）。

> 本项目是**个人自用配置与自动化脚本**，供同样持有 ZX279132 / ZX279133 平台设备的同学参考。刷机有风险，相关风险与后果请自行评估。

---

## 目录

- [1. 项目定位与能力](#1-项目定位与能力)
- [2. 整体架构与四阶段流程](#2-整体架构与四阶段流程)
- [3. 仓库结构](#3-仓库结构)
- [4. 快捷入口](#4-快捷入口)
- [5. 快速开始](#5-快速开始)
- [6. 工作流说明](#6-工作流说明)
- [7. 命名规范（Release / Tag / 附件）](#7-命名规范release--tag--附件)
- [8. 固件配置（3 份分组配置 + 1 份共用插件配置）](#8-固件配置3-份分组配置--1-份共用插件配置)
- [9. 机型注册表（configs/devices.json）](#9-机型注册表configsdevicesjson)
- [10. 支持的 34 款机型与适配状态](#10-支持的-34-款机型与适配状态)
- [11. 下载门户（GitHub Pages）](#11-下载门户github-pages)
- [12. 二次开发与 Fork 指南](#12-二次开发与-fork-指南)
- [13. 故障排查与已知约束](#13-故障排查与已知约束)
- [14. 安全须知](#14-安全须知)
- [15. 致谢与声明](#15-致谢与声明)

---

## 1. 项目定位与能力

| 能力 / 阶段 | 说明 |
| --- | --- |
| 第一阶段：上游检测与触发 | `sync.yml` 定时检测上游 `fxfall/ZWRT@master` 有推送后只调用一次 `build.yml`（无推送则跳过、不占用编译资源）；`workflow_dispatch` 的 `force_build` 默认 `true`，修复推送后触发可跳过 Release tag 比对强制重建；`prepare` job 锁定同一上游完整 SHA / 短 SHA / Tag，供后续阶段共用 |
| 第二阶段：共用插件与封装编译 | `shared-plugins` 固定 `CONFIG_ALL_KMODS=y`（`make defconfig` 后直接改写 `.config` 强制屏蔽除 MT7915/MT7916 与 G7715V5 所需 ath12k 外的全部其它 Wi-Fi 驱动），一次编译全部共用插件、全量 kmods 与 ImageBuilder 封装 |
| 第三阶段：三组并发组装 | `needs: [prepare, shared-plugins]` 等待成功后，用 `strategy.matrix` 让 3 组配置**同时并发**逐机型组装固件；只解包 ImageBuilder 封装并使用第 2 阶段预编译的 ipk，不再重复编译软件包或内核 |
| 第四阶段：合并发布 | `publish` 合并 3 组产物与第 2 阶段两个插件包，统一重算 `sha256sums` 并发布到同一个 Release |
| 三组硬件能力配置 | `my_wifi_fttr.config`（有 WiFi + 下联光口，4 款）、`my_wifi_only.config`（只有 WiFi 无下联光口，1 款）、`my_nowifi.config`（无 WiFi + 无下联光口，2 款）；`my_shared.config`（7 款 profile 全集，供第 2 阶段编译共用插件、内核与 ImageBuilder 封装） |
| 每组按机型出固件 | 第 3 阶段不是只出 3 个固件，而是 3 个分组 job 各自按组内机型逐个执行 ImageBuilder `make image PROFILE=<机型>`，对应生成 `squashfs-sysupgrade.bin` 与 `initramfs.itb`；7 款实机共 7 套固件合并到同一个 Release |
| 共用插件与内核只编一次 | 第 2 阶段以 `configs/my_shared.config`（全 7 款 profile + 359 条 `CONFIG_PACKAGE_*=y`（含 2 个编译选项，实际包 357 个）+ `CONFIG_ALL_KMODS=y` + `make defconfig` 后按 `tmp/.config-package.in` 的 `Wireless Drivers` 子菜单动态屏蔽非白名单 Wi-Fi 驱动 kmod（白名单见 6.1）+ `CONFIG_IB=y`）执行 `prepare → target/compile → package/compile → target/install`，产出 `carrolchen-imagebuilder.tar.zst`（镜像封装）、`carrolchen-kmods-packages.tar.zst` 与 `carrolchen-plugins-packages.tar.zst`；第 3 阶段只解包封装并装入这些预编译 ipk，**不克隆 ZWRT、不跑 feeds、不执行 `make world`、不重复编包** |
| ImageBuilder 镜像封装 | 第 2 阶段打开 `CONFIG_IB=y`（关闭 `IB_STANDALONE`）与分离 XZ initramfs，`target/install` 产出含预编译内核/DTB/host 工具的 ImageBuilder；第 3 阶段用 `scripts/build_initramfs_itb.sh` 直接复用预编译内核 + 每机型 rootfs 组装 `initramfs.itb`，不重编内核 |
| 上游持续跟随 | `sync.yml` 每 4 小时比对 `fxfall/ZWRT@master` 最新提交与最近 Release 内的短 SHA，有更新才触发一次 `build.yml`；手动/修复触发的 `workflow_dispatch` 默认 `force_build=true`，可忽略该比对直接重建；`prepare` job 锁定同一上游 SHA / Tag，四个阶段共用同一提交 |
| 构建加速 | 把耗时最大的编译集中到第 2 阶段一次完成：`zwrt/dl` 与 `zwrt/.ccache` 拆分为两个独立缓存（v6：稳定 key、构建失败也保存、ccache 上限 4 GB）；第 3 阶段 3 组并发只做镜像组装（解包 IB、opkg 安装预编译 ipk、squashfs、FIT）；第 2 阶段构建由 `.github/scripts/build_progress.py` 包装，每 20 秒向日志输出一行实时进度条（百分比/阶段/包进度/ETA） |
| 固件可定制 | 追加第三方 feeds、本地单包主题仓库、菜单冲突修补、关键包强校验；第 2 阶段统一编译全部插件，分组差异只体现在第 3 阶段传入 ImageBuilder 的 `PACKAGES` 列表 |
| 可追溯发布 | 同一上游提交只对应一个 Release，Tag 内嵌上游短 SHA；7 款机型各自 `profiles.json` 分组合并后再统一合并，`sha256sums` 在合并后统一重算 |
| 可视化门户 | 纯标准库 Python 生成静态站，内嵌数据，展示构建状态、34 款机型对照表、7 款实机下载按钮、共用插件包与全量 kmods 归档（已屏蔽除 MT7915/MT7916 与 G7715V5 所需 ath12k 外的全部其它 Wi-Fi 驱动）、刷机指南、Release 历史与全量附件浏览器 |

---

## 2. 整体架构与四阶段流程

```mermaid
flowchart TD
    UP["fxfall/ZWRT@master"] -->|"sync.yml 定时每 4h 比对<br/>上游有推送时触发一次；手动/修复触发可 force_build 强制重建"| P0["build.yml · 第1阶段 prepare<br/>锁定上游完整 SHA / 短SHA / Tag"]
    P0 --> P2["build.yml · 第2阶段 shared-plugins<br/>configs/my_shared.config<br/>CONFIG_ALL_KMODS=y + CONFIG_IB=y（固定）<br/>make prepare → target/compile → package/compile → target/install"]
    P2 -->|"upload-artifact<br/>shared-plugins"| A2["carrolchen-imagebuilder.tar.zst（镜像封装）<br/>carrolchen-kmods-packages.tar.zst<br/>carrolchen-plugins-packages.tar.zst"]
    P2 -->|"needs: [prepare, shared-plugins]<br/>第3阶段 3 组同时启动（matrix 并发）<br/>解包 IB + 装入第2阶段 ipk + 逐机型 make image（不编包）"| B1["并发 job · wifi-fttr<br/>configs/my_wifi_fttr.config（4 款）"]
    P2 -->|"needs: [prepare, shared-plugins]"| B2["并发 job · wifi-only<br/>configs/my_wifi_only.config（1 款）"]
    P2 -->|"needs: [prepare, shared-plugins]"| B3["并发 job · nowifi<br/>configs/my_nowifi.config（2 款）"]
    B1 -->|"upload-artifact build-wifi-fttr"| PUB["build.yml · 第4阶段 publish<br/>合并 3 组 profiles.json / 重算 sha256sums"]
    B2 -->|"upload-artifact build-wifi-only"| PUB
    B3 -->|"upload-artifact build-nowifi"| PUB
    A2 -->|"2 个插件包进入 Release，IB 封装不发布"| PUB
    PUB -->|"发布附件（carrolchen- 前缀）"| REL["GitHub Releases<br/>Tag: zwrt-YYYYMMDD-短SHA"]
    REL -->|"workflow_run 成功后触发"| P["pages.yml<br/>Deploy Pages Portal"]
    DEV["configs/devices.json<br/>34 款机型注册表"] --> P
    P -->|"python scripts/build_pages_site.py"| SITE["site/index.html<br/>site/releases.json"]
    SITE -->|"actions/deploy-pages"| GH["GitHub Pages<br/>carrolchen.github.io/AutoCompileFirmware_ZTE"]
    REL -.->|"Releases API 实时读取"| P
    UP -.->|"Commits API 实时比对"| P
```

**严格顺序说明（与任务流程一一对应）**：

1. **第 1 步 · 检测上游推送**：`sync.yml` 每 4 小时读取 `fxfall/ZWRT@master` 的最新 SHA，与最新 Release 的 Tag 后缀比对；只有上游有新推送才调用一次 `build.yml`。手动/修复触发 `workflow_dispatch` 时 `force_build` 默认为 `true`，会跳过该比对直接调用 `build.yml` 重新编译。
2. **第 2 步 · 编译共用插件 + 全量 kmods + 镜像封装**：`shared-plugins` job 使用 `configs/my_shared.config`，固定 `CONFIG_ALL_KMODS=y`，依次执行 `make prepare`、`make target/compile`、`make package/compile`、`make target/install`；在 `CONFIG_IB=y` 下产出 ImageBuilder 镜像封装（含预编译内核 / DTB / host 工具），同时把全部 kmod ipk 与通用插件 ipk 打成归档并上传 `shared-plugins` artifact。**只有该 job 成功，第 3 阶段才会启动。**
3. **第 3 步 · 3 组并发、每组逐机型组装固件（不再编包）**：`build` job 设置 `needs: [prepare, shared-plugins]` 与 `strategy.matrix`（3 项，`fail-fast: false`）；每组 runner 解包 ImageBuilder 封装，把第 2 阶段的全部 `.ipk` 平铺放入 `imagebuilder/packages/`，然后按组内机型循环执行 `make image PROFILE=<机型> PACKAGES="<该组配置选中的包>"` 生成 `squashfs-sysupgrade.bin`，再调用 `scripts/build_initramfs_itb.sh` 用预编译内核 + 本次 rootfs 组装 `initramfs.itb`。第 3 阶段不克隆上游、不跑 feeds、不编译任何软件包或内核。
4. **第 4 步 · 合并发布**：`publish` job 设置 `needs: [prepare, shared-plugins, build]`，合并 3 组共 7 款机型固件 + 第 2 阶段两个插件包，合并 `profiles.json`，统一重算 `sha256sums`，发布同一个 Release。

> **关于 GitHub Actions 隔离的说明**：每个 job 运行在独立 runner 上，因此第 2 阶段用 ImageBuilder 封装 + 全部预编译 ipk 把构建结果固化到 `shared-plugins` artifact；第 3 阶段解包封装即可完成镜像组装，不依赖 runner 间共享编译目录，也不需要重新编译工具链、插件或内核。3 个分组 job 真正并发、互不污染；`publish` 只发布完整成功的 3 组产物。
---

## 3. 仓库结构

```text
AutoCompileFirmware_ZTE/
├── .github/
│   ├── scripts/
│   │   └── build_progress.py  # 第 2 阶段编译进度条包装器：每 20 秒输出总进度/阶段/包进度/ETA，原样转发 make 输出
│   └── workflows/
│       ├── build.yml          # Build ZWRT Firmware：prepare → shared-plugins → 3 组并发 ImageBuilder 组装 → publish（V0.0.0.1）
│       ├── sync.yml           # Sync ZWRT Source：每 4h 检查上游，有更新才调用一次 build.yml；workflow_dispatch 默认 force_build=true 强制重建（V0.0.0.1）
│       └── pages.yml          # Deploy Pages Portal：生成并部署下载门户
├── configs/
│   ├── my_shared.config       # 第 2 阶段专用：7 款 profile + 359 条 CONFIG_PACKAGE_*=y（含 2 个编译选项，实际包 357 个）+ CONFIG_ALL_KMODS=y + CONFIG_IB=y
│   ├── my_wifi_fttr.config    # 有 WiFi + 有下联光口组（4 款，357 条 CONFIG_PACKAGE_*=y）
│   ├── my_wifi_only.config    # 只有 WiFi 无下联光口组（1 款 F7615TV3，355 条选择，剔除 2 个 FTTR 包）
│   ├── my_nowifi.config       # 无 WiFi + 无下联光口组（2 款，339 条选择，按无 WiFi 规则剔除 18 个 WiFi/FTTR 相关包）
│   └── devices.json           # 机型注册表：34 款机型元数据 + 7 款实机标记
├── patches/
│   ├── batman-adv/
│   │   └── Makefile           # 覆盖 feeds/routing/batman-adv 包定义：Linux 7.3 Kbuild 已不再读取 EXTRA_CFLAGS，改用 KCFLAGS 传递 PKG_EXTRA_CFLAGS（CONFIG_BATMAN_ADV_* 宏）
│   ├── luci-app-shortcutmenu/
│   │   └── Makefile           # 覆盖 feeds/small/luci-app-shortcutmenu 包定义：apk 要求版本号以数字开头，PKG_VERSION 由 v0.0.5 改为 0.0.5
│   ├── fibocom-qmi-wwan/
│   │   └── 012-kernel-7.x-hrtimer-setup.patch  # 内核 6.15+ 兼容补丁：hrtimer_init -> hrtimer_setup
│   ├── jool/
│   │   └── 110-kernel-7.3-percpu-stats.patch  # 内核 7.3 兼容补丁：jstat_query 改用 per_cpu_ptr，避开被移除的 snmp_fold_field 导出
│   ├── libpfring/
│   │   └── Makefile           # 覆盖为上游 immortalwrt/packages master 的 9.4.0 包定义（codeload tar + SHA256），内核模块编译参数由 EXTRA_CFLAGS 迁移为 KCFLAGS
│   ├── macremapper/
│   │   └── 03-kernel-7.x-strscpy.patch  # 内核 7.3.10 兼容补丁：macremapper 的 strncpy -> strscpy / strscpy_pad
│   ├── netatop/
│   │   └── 001-kernel-7.3-strscpy.patch  # 内核 7.3.10 兼容补丁：netatop 的 strncpy -> strscpy_pad 并补齐 <linux/string.h>
│   ├── oaf/
│   │   └── 001-kernel-7.3-strncpy-compat.patch  # 内核 7.3.10 兼容补丁：oaf 全部 strncpy -> 本地 oaf_compat_strncpy（保留零填充与切片语义）
│   ├── open-app-filter/
│   │   └── 001-kernel-7.3-strncpy-compat.patch  # 内核 7.3.10 兼容补丁：open-app-filter 内核模块 28 处 strncpy -> 本地 oaf_compat_strncpy（保留零填充与切片语义）
│   ├── speedtest-web/
│   │   └── Makefile           # 同一固定提交改用 codeload tar + SHA256（替代原 git 源）
│   ├── speedtestcli/
│   │   └── Makefile           # 改用 Ookla 官方 aarch64 CLI 1.2.0 tar + SHA256（替代已 404 的原下载源）
│   ├── v4l2loopback/
│   │   └── 001-kernel-6.18-v4l2-fh-api.patch  # 内核 6.18+/7.3 兼容补丁：v4l2_fh_add/del 增加 file 参数并改用 file_to_v4l2_fh 访问器
│   └── xtables-addons/
│       └── 600-kernel-7.3-xtables-compat.patch  # 内核 7.3 兼容补丁：Kbuild EXTRA_CFLAGS -> ccflags-y，strncpy/del_timer/from_timer -> strscpy/timer_delete/timer_container_of，rtsp 改用 nf_ct_helper_init 与双参数 register
├── scripts/
│   ├── build_initramfs_itb.sh # 第 3 阶段：复用预编译内核 + IB rootfs 直接组装 initramfs.itb
│   ├── build_pages_site.py    # 门户生成器（纯标准库，产出 index.html / releases.json / .nojekyll）
│   └── portal_assets/
│       ├── __init__.py
│       ├── template.py        # HTML 外壳与 <script> 注入
│       ├── css.py             # 浅色 / 深色主题变量与组件样式
│       ├── body.py            # 页面 HTML 骨架（状态卡 / 机型表 / 指南 / 历史）
│       └── js.py              # 前端逻辑（渲染、筛选、指南切换、主题、远端刷新）
└── README.md
```

> 历史沿革：`configs/my.config`（单一 7 款配置）已在 V3.0 拆分删除；V3.0 的 `configs/my_wifi.config`（5 款混编）已在 V4.0 拆为 `my_wifi_fttr.config`（4 款）与 `my_wifi_only.config`（1 款）并删除。旧 Release 正文里的 `configs/my.config` / `configs/my_wifi.config` 链接属于历史记录。

---

## 4. 快捷入口

| 入口 | 地址 |
| --- | --- |
| 固件下载门户 | <https://carrolchen.github.io/AutoCompileFirmware_ZTE/> |
| 仓库 Releases | <https://github.com/CarrolChen/AutoCompileFirmware_ZTE/releases> |
| Actions 构建记录 | <https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions> |
| 姊妹站 · U-Boot 引导中心 | <https://carrolchen.github.io/AutoCompileUboot_ZTE/>（仓库：[AutoCompileUboot_ZTE](https://github.com/CarrolChen/AutoCompileUboot_ZTE)） |
| 上游固件仓库 | <https://github.com/fxfall/ZWRT>（`master` 分支） |
| 上游刷机文档 | <https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md> |
| 上游 U-Boot 仓库 | <https://github.com/fxfall/zwrt-uboot> |

---

## 5. 快速开始

### 5.1 只想下载固件

1. 打开下载门户，在「固件下载」表中找到自己的机型（带 **★ 我的实机** 徽章的 7 款才提供下载按钮）。
2. 下载 `...-squashfs-sysupgrade.bin`（写闪存的正式升级包）与/或 `...-initramfs.itb`（TTL / TFTP 内存引导包）。
3. 下载 `sha256sums` 校验完整性：`sha256sum -c sha256sums --ignore-missing`（Windows 可用 `certutil -hashfile <文件> SHA256` 手动比对）。
4. 如需离线安装额外插件，可下载第 2 阶段共享插件包：`carrolchen-kmods-packages.tar.zst`（全量内核模块）与 `carrolchen-plugins-packages.tar.zst`（全部通用插件 ipk），三组固件共用。
5. **首次刷入前请先读上游刷机文档**，按机型对应教程完成备份后再动手。

### 5.2 手动触发一次编译（维护者）

1. 进入 **Actions → Build ZWRT Firmware → Run workflow**。
2. 填写参数（只有 1 个，直接运行即可）：

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `enable_ccache` | boolean | `true` | 仅第 2 阶段 `shared-plugins` 使用：启用 ccache + `dl` 缓存加速；第 3 阶段只做 ImageBuilder 镜像组装，不编译 |

> 说明：V3.0 的 `config_file` 输入已移除（由第 3 阶段 3 组配置矩阵固定调度）；`all_kmods` 输入也已移除——第 2 阶段 `shared-plugins` **固定开启** `CONFIG_ALL_KMODS=y`，无需手工勾选，也不能在分组配置里单独关闭；工作流在 `make defconfig` 后按 `Wireless Drivers` 子菜单动态屏蔽非白名单 Wi-Fi 驱动 kmod，白名单仅保留无线核心栈、MT7915/MT7916 驱动链路及 G7715V5 必需的 ath12k 链路（详见 6.1）。

3. 工作流会严格按顺序自动执行：`prepare` → `shared-plugins`（第 2 阶段：编译共用插件与全量 kmods + ImageBuilder 封装）→ `build` 矩阵 3 组**同时并发**组装固件（不重复编包）→ `publish` 合并发布。
4. 任意阶段失败都会阻止 `publish` 发布半成品；`build` 三组设置 `fail-fast: false`，某一组失败时另外两组仍会跑完以便查看完整日志。
5. 发布成功后自动触发 `pages.yml` 重建下载门户。

### 5.3 定时同步上游

`sync.yml` 已按 `cron: "0 */4 * * *"`（UTC，即北京时间 00/04/08/12/16/20 点）自动运行，无需人工干预；也可以在 Actions 页手动触发。`workflow_dispatch` 的 `force_build` 默认为 `true`，会跳过 Release tag 比对直接调用一次 `build.yml`（修复推送后使用）；定时触发仍仅在上游 `master` 分支有新提交时调用一次 `build.yml`，由 `build.yml` 严格执行上述四阶段流程。

---

## 6. 工作流说明

### 6.1 `build.yml` — Build ZWRT Firmware（V0.0.0.1）

- **触发方式**：仅 `workflow_dispatch`（手动）与 `workflow_call`（被 `sync.yml` 调用）。普通 `push` 不会触发编译。
- **并发控制**：工作流级 `concurrency.group = zwrt-firmware-build`，`cancel-in-progress: false`，同一时刻只跑一套编译，后来的触发排队等待，避免多组矩阵撞车。
- **权限**：`contents: write`。
- **Job 依赖图**：`prepare` → `shared-plugins` → `build`（matrix 3 项，并发）→ `publish`；`build` 的 `needs: [prepare, shared-plugins]` 是硬约束，保证 3 组共 7 款固件一定在第 2 阶段插件、内核与 ImageBuilder 封装全部完成后才开始组装。

| Job | 阶段 | 作用 |
| --- | --- | --- |
| `prepare` | 第 1 阶段 | `git ls-remote` 读取 `fxfall/ZWRT@master` 最新完整 SHA，生成 7 位短 SHA 与 `tag=zwrt-<北京时间 YYYYMMDD>-<短SHA>`，作为工作流 `outputs` 供后续所有 job 共用 |
| `shared-plugins` | 第 2 阶段 | 使用 `configs/my_shared.config`，固定 `CONFIG_ALL_KMODS=y`（`make defconfig` 后改写 `.config` 强制屏蔽除 MT7915/MT7916 与 G7715V5 所需 ath12k 外的全部其它 Wi-Fi 驱动）+ `CONFIG_IB=y`，执行 `make prepare → make target/compile → make package/compile → make target/install`；产出 `carrolchen-imagebuilder.tar.zst`（镜像封装）、`carrolchen-kmods-packages.tar.zst`、`carrolchen-plugins-packages.tar.zst` 并上传 `shared-plugins` artifact |
| `build`（矩阵） | 第 3 阶段 | `fail-fast: false`；`needs: [prepare, shared-plugins]`；三个矩阵任务分别解包同一份 ImageBuilder 封装、装入同一批第 2 阶段 ipk，再按各自分组配置逐个机型 `make image` 组装并上传 `build-wifi-fttr` / `build-wifi-only` / `build-nowifi` artifact；**不克隆 ZWRT、不跑 feeds、不编译任何包或内核、不启用 ALL_KMODS** |
| `publish` | 第 4 阶段 | 下载 `shared-plugins` 与 3 组 `build-*` artifacts；只取 2 个插件包、跳过 ImageBuilder 封装；合并 3 份 `profiles.json` 为一份；统一重算 `sha256sums`；校验 7 款机型的 `sysupgrade.bin` 与 `initramfs.itb` 齐全后发布同一个 Release |

- **第 2 阶段 `shared-plugins` 关键步骤**：

| 步骤 | 作用 |
| --- | --- |
| Checkout / Free disk space / Install build dependencies | 检出本仓库并准备 OpenWrt 编译环境（含 `ccache`、`zstd`、`squashfs-tools` 等） |
| Clone fxfall/ZWRT (master @ pinned commit) | 按 `prepare` 锁定的完整 SHA 浅抓取并 detached checkout，校验 HEAD 一致 |
| Restore dl cache / Restore ccache | 分别用 `actions/cache/restore@v4` 恢复 `zwrt/dl`（key `zwrt-dl-v6-<短SHA>`）与 `zwrt/.ccache`（key `zwrt-ccache-v6-shared-<短SHA>-<configs/my_shared.config 与 patches/** 哈希>`），不再带 `run_id`；恢复后输出命中情况、目录大小与 `ccache -s` |
| Save ccache / Save dl cache | 构建步骤结束后（含构建失败）用 `actions/cache/save@v4` 写回两个缓存；`cache-hit=true` 时跳过重复上传 |
| Add custom feeds / plugins | 追加 feeds：`vantage`、`maofan`、`kenzok8`、`small`；单包主题仓库 `luci-theme-smartisan`、`luci-theme-lusion` 浅克隆到 `package/custom/` |
| Update & install feeds | `feeds update -a`；用 [stackia/rtp2httpd](https://github.com/stackia/rtp2httpd) 最新 release 原地覆盖内置 `rtp2httpd` / `luci-app-rtp2httpd`；删除 `small` 源中重名的 `openwrt-natmap` / `luci-app-natmap` |
| Patch macremapper for Linux 7.3 | 将仓库内 `patches/macremapper/03-kernel-7.x-strscpy.patch` 复制到 `feeds/packages/kernel/macremapper/patches/`，为该包补充内核 7.3.10 兼容补丁：`mrm_rcdb.c` 的 `strncpy` 改为 `strscpy`，`mrm_runconf.c` 显式引入 `<linux/string.h>` 并把 `strncpy` 改为 `strscpy_pad`；随包编译自动应用 |
| Apply Linux 7.3 package compatibility overlays (fibocom / jool / libpfring / speedtest-web / netatop / oaf / open-app-filter / speedtestcli / ovpn-dco / quectel-qmi-wwan / v4l2loopback / xtables-addons / batman-adv / luci-app-shortcutmenu) | 注入 `patches/fibocom-qmi-wwan/012-kernel-7.x-hrtimer-setup.patch`，把 `hrtimer_init` 与回调赋值改为 `hrtimer_setup(..., rmnet_usb_tx_agg_timer_cb, CLOCK_MONOTONIC, HRTIMER_MODE_REL)`；注入 `patches/jool/110-kernel-7.3-percpu-stats.patch`，将 Jool 的 `jstat_query()` 改为直接读取 `per_cpu_ptr(stats->mib, cpu)->mibs[i]`，避开 Linux 7.3 移除的 `snmp_fold_field` 导出符号；用 `patches/libpfring/Makefile` 将 `feeds/packages/libs/libpfring` 覆盖为上游 master 的 9.4.0 包定义（codeload tar + SHA256）；用 `patches/speedtest-web/Makefile` 将 `feeds/small/speedtest-web` 改为同一固定提交的 codeload tar + SHA256 下载，V0.0.0.1（Run 83）起同一覆盖 Makefile 增加 `upx/host` 构建依赖并把 UPX host 调用从 `STAGING_DIR_HOST/bin/upx` 修正为优先解析 `STAGING_DIR_HOSTPKG/bin/upx` 与 PATH；V0.0.0.1（Run 84）进一步移除 `Build/Compile` 内 `ifeq/endif`（GNU make 在 recipe 展开时不会预处理条件语法，会被 shell 当作命令报错）并直接去掉 UPX 压缩步骤，仅保留 `$(call GoPackage/Build/Compile)`；V5.13 起注入 `patches/netatop/001-kernel-7.3-strscpy.patch`，为 `feeds/packages/admin/netatop` 补齐 `<linux/string.h>` 并把 `module/netatop.c` 的 `strncpy` 改为 `strscpy_pad`；V5.14 起向 `feeds/small/oaf/patches/` 注入 `patches/oaf/001-kernel-7.3-strncpy-compat.patch`，新增 `oaf_compat.h` 的 `oaf_compat_strncpy()` 替换 `fwx_main.c` / `fwx_client_fs.c` / `fwx_utils.c` 共 30 处 `strncpy`，保留零填充与切片拷贝语义，V5.16 起同时为 `fwx_client.c` 显式加入 `<linux/netfilter_ipv4.h>` 以提供 Linux 7.3 下缺失的 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST`；V5.14 起用 `patches/speedtestcli/Makefile` 将 `feeds/small/speedtestcli` 覆盖为 Ookla 官方 aarch64 CLI 1.2.0 固定 tar + SHA256 并自定义解包；V5.17 起在 `patches/open-app-filter/overlay.mk`（由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`）中把 `patches/open-app-filter/001-kernel-7.3-strncpy-compat.patch` 安装到 `feeds/packages/net/open-app-filter/patches/`，为 OpenAppFilter@569f93bf 内核模块 `app_filter.c` / `af_utils.c` / `af_client_fs.c` 共 28 处 `strncpy` 替换为保留零填充与切片语义的本地 `oaf_compat_strncpy()`，修复 Linux 7.3.10 下 `implicit declaration of function 'strncpy'`（Run 67）；V5.18 起同一 overlay 同时安装 `patches/open-app-filter/002-kernel-7.3-netfilter-priority.patch`，为 `oaf/src/af_client.c` 显式加入 `<linux/netfilter_ipv4.h>` 以提供 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST`，修复 Run 69；V5.19 起同一 overlay 同时安装 `patches/ovpn-dco/002-module-version-fallback.patch` 到 `feeds/packages/kernel/ovpn-dco/patches/`，为 ovpn-backports@7.3.0.2026100801 的 `drivers/net/ovpn/main.c` 的 `MODULE_VERSION(OVPN_MODULE_VERSION)` 增加缺省版本宏回退，修复 Run 70；V5.20 起同一 overlay 同时将 `patches/quectel-qmi-wwan/011-fix-build-for-kernel-6.12.patch` 覆盖到 `feeds/packages/kernel/quectel-qmi-wwan/patches/`，在 Linux 6.17+ 屏蔽已移除的 `struct usbnet.bh`/`usbnet_bh` tasklet 劫持，在 Linux 6.18+ 将 `hrtimer_init` 与回调赋值改为 `hrtimer_setup`，修复 Run 71；V0.0.0.1（2026-12-31，Run 76）起在 `patches/open-app-filter/overlay.mk`（由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`）中把 `patches/v4l2loopback/001-kernel-6.18-v4l2-fh-api.patch` 安装到 `feeds/packages/kernel/v4l2loopback/patches/` `patches/v4l2loopback/001-kernel-6.18-v4l2-fh-api.patch`，回移上游 v4l2loopback 0.15.2/0.15.3 的 Linux 6.18+ 兼容修复（`v4l2_fh_add(&fh, file)` / `v4l2_fh_del(&fh, file)` 双参数调用、`file_to_v4l2_fh()` 访问器兼容宏及 `#include <linux/timer.h>`），修复 Run 76 第 2 阶段 `v4l2loopback 0.15.1` 的 `v4l2loopback.c:2337/2386: too few arguments to function 'v4l2_fh_add' / 'v4l2_fh_del'`；V0.0.0.1（2026-12-31，Run 78）起同一 overlay 同时把 `patches/xtables-addons/600-kernel-7.3-xtables-compat.patch` 安装到 `feeds/packages/net/xtables-addons/patches/`，将 `ACCOUNT` / `pknock` / `LUA` 的 Kbuild `EXTRA_CFLAGS` 改为 `ccflags-y`，内核侧 `strncpy` 改为 `strscpy`（LUA 按原语义保留 `memcpy`），`del_timer` 改为 `timer_delete`、`from_timer` 改为 `timer_container_of`，并把 `rtsp` 的 helper 注册迁移到 `nf_ct_helper_init()` + 双参数 `nf_conntrack_helper_register()`，修复 Run 78 第 2 阶段 `xtables-addons 3.27` 的 `ACCOUNT/xt_ACCOUNT.c:40: fatal error: compat_xtables.h: No such file or directory` 及同包后续 7.3 API 不兼容；V0.0.0.1（2026-12-31，Run 79）起在 `patches/open-app-filter/overlay.mk` 中把 `patches/batman-adv/Makefile` 覆盖到 `feeds/routing/batman-adv/Makefile`，将 `Build/Compile` 中的 `EXTRA_CFLAGS="$(PKG_EXTRA_CFLAGS)"` 改为 `KCFLAGS="$(KCFLAGS) $(PKG_EXTRA_CFLAGS)"`，并把 `patches/libpfring/Makefile` 的 pf_ring 内核模块编译参数同样由 `EXTRA_CFLAGS` 改为 `KCFLAGS`；V0.0.0.1（Run 80）起同一 overlay 同时把 `patches/luci-app-shortcutmenu/Makefile` 覆盖到 `feeds/small/luci-app-shortcutmenu/Makefile`，将 `PKG_VERSION:=v0.0.5` 改为 `PKG_VERSION:=0.0.5`，修复 apk 报 `package version is invalid`；上述十四项均非 Wi-Fi 包，不改变 `CONFIG_ALL_KMODS=y` 与无线白名单 |
| Patch LuCI menu conflict | 将 Vantage 仪表盘从 `admin/dashboard` 迁移到 `admin/status/vantage`，保留 Maofan 为首页，两者共存 |
| Apply shared .config | 复制 `configs/my_shared.config`，按参数追加 `CONFIG_DEVEL=y` / `CONFIG_CCACHE=y`，**固定追加 `CONFIG_ALL_KMODS=y`**；`make defconfig` 后解析 `tmp/.config-package.in` 的 `Wireless Drivers` 子菜单，枚举全部无线驱动 kmod 并用 `sed` 把白名单之外的所有包写为 `# ... is not set`（含此前已知不兼容的 ath9k / carl9170 / b43）；白名单：`kmod-cfg80211`、`kmod-mac80211`、`kmod-mt76-core`、`kmod-mt76-connac`、`kmod-mt7915e`、`kmod-mt7915-firmware`、`kmod-mt7916-firmware`、`kmod-ath`、`kmod-qcom-qmi-helpers`、`kmod-ath12k`。再校验 `CONFIG_ALL_KMODS=y`、`CONFIG_IB=y`、关闭 `IB_STANDALONE`、`CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y`、firewall/firewall4 不冲突、10 个关键包为 `=y`、白名单全部保持选中、黑名单全部不再处于选中状态 |
| Download sources | `make download -j$(nproc)`，清理 `dl/` 顶层小于 1 KB 的异常文件 |
| Build shared packages + ImageBuilder kit | 由 `.github/scripts/build_progress.py` 包装并依次执行 `make prepare` → `make target/compile` → `make package/compile` → `make target/install`（均以 `make -j"$(nproc)"` 单次并行执行并快速失败，不再回退 `-j1 V=s` 串行重跑）；脚本原样转发 make 输出，并每 20 秒追加一行 `[编译进度] 进度条+百分比 · 阶段 n/4 · 已用 · 预计剩余 · 已编译 X/Y 包 · 当前包`；`target/install` 在 `CONFIG_IB=y` 下同时产出 ImageBuilder 封装 tar.zst |
| Collect shared artifacts | 校验 ImageBuilder tar.zst 存在且非空；打包 `carrolchen-kmods-packages.tar.zst` 与 `carrolchen-plugins-packages.tar.zst`；校验 3 个归档均 ≥ 1 MB |
| Upload shared artifacts | 上传 `shared-plugins` artifact（保留 3 天） |

- **第 3 阶段矩阵配置（3 组并发；组内按机型逐个组装）**：

| `id` | 展示名 | 配置文件 | 组内机型 |
| --- | --- | --- | --- |
| `wifi-fttr` | 有 WiFi + 下联光口组（4 款） | `configs/my_wifi_fttr.config` | `zte_g7615` / `zte_g7615av5` / `zte_g7615v2` / `zte_g7715v5` |
| `wifi-only` | 只有 WiFi 无下联光口组（1 款） | `configs/my_wifi_only.config` | `zte_f7615tv3` |
| `nowifi` | 无 WiFi + 无下联光口组（2 款） | `configs/my_nowifi.config` | `star_sg350h` / `zte_f7005mv3` |

- **第 3 阶段 `build` job 主要步骤**：
  - **Checkout config repo**：只需要本仓库的循环脚本、`configs/*.config` 与 `scripts/build_initramfs_itb.sh`，**不克隆 ZWRT、不准备 feeds、不执行任何编译**；
  - **Download shared artifact**：下载第 2 阶段的 ImageBuilder 封装 + kmods/plugins 两个 ipk 归档；
  - **Unpack ImageBuilder kit + load prebuilt ipk**：解包封装到 `imagebuilder/`；把 kmods/plugins 归档中的全部 `.ipk` 平铺复制到 `imagebuilder/packages/`；校验 `libc_*.ipk` 与 `kernel_*.ipk` 存在；把 `imagebuilder/repositories.conf` 改写为仅本地 `src imagebuilder file:packages`，禁止访问在线 feed；
  - **Assemble per-device firmware**：断言分组配置不含 `CONFIG_ALL_KMODS=y`；从分组配置提取 `CONFIG_PACKAGE_*=y` 作为 `PACKAGES`，按组内机型逐个执行 `make image PROFILE=<机型> PACKAGES=<该组包列表> BIN_DIR=<该机型输出目录>`；随后调用 `scripts/build_initramfs_itb.sh` 用预编译内核 + 本次 rootfs 生成 `initramfs.itb`；
  - **Collect artifacts**：把 `zwrt-*` 改名为 `carrolchen-*`（固件内部版本标识仍为 ZWRT）；`rootfs.cpio.gz` 等无机型名附件加 `carrolchen-<group>-<slug>-` 前缀，避免组内/组间冲突；合并该组各机型 `profiles.json`（改写文件名并合并 profiles/default_packages）；复制组级 `config/version/feeds.buildinfo`；删除 `sha256sums` 留待 `publish` 统一重算；
  - **Upload build artifacts**：上传 `build-<id>` artifact（保留 3 天）。

- **第 4 阶段 `publish` 合并规则**：
  1. 下载 `shared-plugins`（只取 `carrolchen-kmods-packages.tar.zst`、`carrolchen-plugins-packages.tar.zst`，跳过 ImageBuilder 封装与中间 buildinfo）与 3 组 `build-*` artifacts；
  2. 先拷贝第 2 阶段插件包到 `release/`；再逐个拷贝 3 组固件产物（跳过 `profiles.json` / `sha256sums` / ImageBuilder 封装），若出现未预期重名文件立即失败；
  3. 合并三份 `profiles.json` 的 `profiles` 映射，合并 `default_packages`、取较大的 `source_date_epoch`，输出一份包含 7 款机型的 `profiles.json`；
  4. 在 `release/` 内用 `sha256sum` 对除 `sha256sums` 外的所有文件统一重算校验清单（覆盖 3 组共 7 款机型固件、类前缀共享附件与两个插件包）；
  5. 校验 7 款机型的 `*-squashfs-sysupgrade.bin` 与 `*-initramfs.itb`、2 个插件包均存在，且 ImageBuilder 封装未混入 Release 后，用 `softprops/action-gh-release@v2` 发布到 `prepare` 锁定的 Tag。

- **关键构建校验（任一不满足立即失败）**：
- 第 2 阶段：`CONFIG_ALL_KMODS=y`、`CONFIG_IB=y`、`CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y` 必须生效；`CONFIG_IB_STANDALONE` 不得开启；`firewall` / `firewall4` 不可同时开；10 个关键包必须为 `=y`；`Wireless Drivers` 子菜单下除白名单（`kmod-cfg80211` / `kmod-mac80211` / `kmod-mt76-core` / `kmod-mt76-connac` / `kmod-mt7915e` / `kmod-mt7915-firmware` / `kmod-mt7916-firmware` / `kmod-ath` / `kmod-qcom-qmi-helpers` / `kmod-ath12k`）外的全部无线驱动 kmod 必须在 `make defconfig` 后直接改写 `.config` 强制写为 `not set`；白名单包必须保持选中，黑名单包不得再处于选中状态；ImageBuilder tar.zst 与两个 ipk 归档均须存在且 ≥ 1 MB。
  - 第 3 阶段：分组配置不得包含 `CONFIG_ALL_KMODS=y`；封装 `.config` 必须为分离 initramfs；`packages/` 中必须装入了 ipk 且含 `libc_*.ipk` / `kernel_*.ipk`；每款机型必须产出 `*-squashfs-sysupgrade.bin` 与 `*-initramfs.itb`。

### 6.2 `sync.yml` — Sync ZWRT Source（V0.0.0.1）

- **触发方式**：`schedule`（`0 */4 * * *`）+ `workflow_dispatch`（输入 `force_build`，boolean，默认 `true`）。
- **判定逻辑**：
  1. `git ls-remote https://github.com/fxfall/ZWRT.git refs/heads/master` 读取上游最新 SHA；
  2. 若 `force_build=true`（手动/修复推送后触发，默认即 true），跳过后续 Release tag 比对，直接令 `changed=true` 调用一次 `build.yml`；
  3. 定时触发或 `force_build=false` 时，读取本仓库 `releases/latest` 的 `tag_name`：若无 Release，或最新 Tag 不以 `-<上游短SHA>` 结尾，则 `changed=true`，否则跳过；
  4. 需要构建时调用一次 `build.yml`（只传 `enable_ccache: true`）；`build.yml` 内部严格按 `prepare → shared-plugins（编译插件+全量 kmods+ImageBuilder 封装）→ 3 组并发组装（不重复编包）→ publish` 执行。`sync.yml` 不直接调用矩阵，也不传 `config_file` / `all_kmods`。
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
| 短 SHA | 当次第 2 阶段与第 3 阶段三组组装共同使用的上游提交 7 位短 SHA，与 Release 正文 `- Source:` 一致 |

- Release 名称：`ZWRT <tag>`。
- Release 正文模板：
  ```markdown
  - Source: `fxfall/ZWRT@master` (`<完整 SHA>`)
  - Config: `configs/my_wifi_fttr.config`（有 WiFi + 下联光口组：`zte_g7615` / `zte_g7615av5` / `zte_g7615v2` / `zte_g7715v5`）
  - Config: `configs/my_wifi_only.config`（只有 WiFi 无下联光口组：`zte_f7615tv3`）
  - Config: `configs/my_nowifi.config`（无 WiFi + 无下联光口组：`star_sg350h` / `zte_f7005mv3`）
  - Build: 第 2 阶段 `shared-plugins`（all_kmods=true）一次编译全部共用插件 + 全量 kmods + ImageBuilder 镜像封装 → 第 3 阶段 3 组配置矩阵并发，复用第 2 阶段 ipk 逐机型组装 7 款固件（不重复编包）→ 第 4 阶段 `publish` 合并为同一个 Release
  ```
- 解析正则（`scripts/build_pages_site.py` 顶部）：`TAG_RE = ^zwrt-(?P<date>\d{8})-(?P<sha>[0-9a-fA-F]{7,40})$`。

### 7.2 附件文件名（`carrolchen-` 前缀 + 分组类前缀）

自 **Beta V2.3** 起，`Collect artifacts` 步骤把 OpenWrt 原生 `zwrt-*` 发布附件统一改名为 `carrolchen-*`；自 **Beta V4.0** 起，三组并发生成的共享附件再加 `<wifi-fttr|wifi-only|nowifi>` 类前缀，避免合并冲突；自 **Beta V5.0** 起，第 3 阶段改为 ImageBuilder 按机型组装，`rootfs.cpio.gz` 按机型加 `<group>-<slug>` 前缀。**固件内部版本标识（`VERSION_DIST=ZWRT`）不变**，仅改发布附件的文件名。

| 附件 | 范围 | 说明 |
| --- | --- | --- |
| `carrolchen-zte-zx27913x-<slug>-squashfs-sysupgrade.bin` | 按机型（7 款） | 写闪存的正式升级包（squashfs rootfs + 内核） |
| `carrolchen-zte-zx27913x-<slug>-initramfs.itb` | 按机型（7 款） | 内存引导包：TTL / TFTP 加载运行，不写闪存，断电即复原；由第 3 阶段 `scripts/build_initramfs_itb.sh` 复用预编译内核 + rootfs 生成 |
| `carrolchen-zte-zx27913x-<slug>.manifest` | 按机型（7 款） | 每款机型本次构建安装的全部软件包与版本清单（由 `zwrt-*` 改名而来） |
| `carrolchen-kmods-packages.tar.zst` | **第 2 阶段 · 三组共用一份** | 全量内核模块归档（固定 `all_kmods=true`）；解压后为 `packages/` 目录，内含全部 `kmod-*` `.ipk`。由 `shared-plugins` job 一次产出 |
| `carrolchen-plugins-packages.tar.zst` | **第 2 阶段 · 三组共用一份** | 全部通用插件 ipk 归档（`aarch64_cortex-a53/{base,packages,luci,routing,telephony,...}`）；由 `shared-plugins` job 一次产出 |
| `carrolchen-<wifi-fttr\|wifi-only\|nowifi>-<slug>-rootfs.cpio.gz` | 按机型（7 款） | 每款机型各自的 rootfs 归档（第 3 阶段 ImageBuilder 组装产出；若同时产出 `rootfs.tar.gz` 也按同样规则加组前缀与 slug） |
| `carrolchen-<wifi-fttr\|wifi-only\|nowifi>-config.buildinfo` / `…-feeds.buildinfo` / `…-version.buildinfo` | 按分组共享 | 三组各自的配置摘要、feeds 版本与版本标识 |
| `profiles.json` | 合并共享 | 三组机型 profile / 镜像元数据合并后的单文件（7 款），文件名不变 |
| `sha256sums` | 合并共享 | `publish` job 对最终全部附件统一重算的 SHA256 清单（无扩展名，文件名不变） |

- **历史兼容**：2026-12-26 之前的旧 Release 附件仍为 `zwrt-` 前缀且没有类前缀，不做追溯改名；V3.0 的旧 Release 共享附件为 `carrolchen-wifi-*` / `carrolchen-nowifi-*`；本页 `ASSET_RE` 同时兼容 `zwrt-` / `carrolchen-` 两种固件前缀；`classify_shared()` 依据 `kmods`、`plugins`、`-rootfs.`、`.manifest`、`.buildinfo` 等特征识别共享附件，并把 `carrolchen-kmods-packages.tar.zst` / `carrolchen-plugins-packages.tar.zst` 分别归类为 `kmods` / `plugins` 展示。
- 各机型 SoC 前缀以实际产物为准（例如 `zte_g7615` 的产物前缀为 `carrolchen-zte-zx279132-zte_g7615-…`，其余 6 款多为 `carrolchen-zte-zx279133-…`）。

---

## 8. 固件配置（3 份分组配置 + 1 份共用插件配置）

- **当前版本**：V0.0.0.1（2026-12-31 起仓库版本、工作流版本与固件版本统一为 `V0.0.0.1`；上游固定为 `fxfall/ZWRT@master`），采用「1 份共用插件 + ImageBuilder 封装配置 + 3 份分组固件配置」；第 3 阶段不再重复编包，只做 ImageBuilder 镜像组装；2027-01-01 修复 Run 84（`53018901978`）第 2 阶段 `speedtest-web` 编译失败（Build/Compile 内 ifeq/endif 被当作 shell 语句导致语法错误，已移除条件与 UPX 步骤，并新增断点续编 artifact：失败时保存 build_dir/staging_dir/bin、下次同上游提交自动恢复跳过已编译包）；2027-01-01 修复 Run 83（`52998095043`）第 2 阶段 `speedtest-web` 编译失败（覆盖 Makefile 的 UPX host 路径改为 `STAGING_DIR_HOSTPKG/bin/upx`/PATH 解析并增加 `upx/host` 依赖）；2026-12-31 修复 Run 80（`52958452907`）第 2 阶段 `luci-app-shortcutmenu` apk 打包失败：`ERROR: info field version has invalid value: package version is invalid`（产物 `luci-app-shortcutmenu-v0.0.5-r1.apk`）；根因是 small feed 包 Makefile 的 `PKG_VERSION:=v0.0.5` 带前导 v，apk 版本号必须以数字开头。新增 `patches/luci-app-shortcutmenu/Makefile` 改为 `0.0.5`，由 `patches/open-app-filter/overlay.mk` 在 `make defconfig` 元数据解析阶段覆盖安装；跨 feeds 预检确认其他已启用包无此问题；全量 kmod 与无线白名单保持不变。 2026-12-31 修复 Run 79（`52934494879`）第 2 阶段 `batman-adv 2025.4` 在 Linux 7.3.10 下编译失败：`bat_v.c:816` 等报 `struct batadv_hard_iface has no member named bat_v`，并报 `batadv_v_mesh_init`/`batadv_v_mesh_free`/`batadv_v_init` 重定义；根因是 routing feed 的 `batman-adv/Makefile` 仍以 `EXTRA_CFLAGS="$(PKG_EXTRA_CFLAGS)"` 向 Kbuild 传递 `CONFIG_BATMAN_ADV_BATMAN_V` 等编译宏，而 Linux 7.3 Kbuild 已不再读取 `EXTRA_CFLAGS`，导致 `bat_v.o` 虽被 Kbuild 按 `CONFIG_BATMAN_ADV_BATMAN_V=m` 拉入编译，但 C 预处理阶段缺少该宏（`bat_v.h` 走 `#else` 分支生成 static inline 存根、`types.h` 不包含 `bat_v` 成员）；新增 `patches/batman-adv/Makefile` 覆盖 `feeds/routing/batman-adv/Makefile`，将内核模块编译调用改为 `KCFLAGS="$(KCFLAGS) $(PKG_EXTRA_CFLAGS)"`，并在 `patches/open-app-filter/overlay.mk` 中安装；同时把 `patches/libpfring/Makefile` 中 pf_ring 模块的 `EXTRA_CFLAGS` 同步改为 `KCFLAGS`，全量 kmod 与无线白名单保持不变。2026-12-31 修复 Run 78（`52907135454`）第 2 阶段 `xtables-addons 3.27` 在 Linux 7.3.10 下编译失败：`extensions/ACCOUNT/xt_ACCOUNT.c:40: fatal error: compat_xtables.h: No such file or directory`，根因是 `ACCOUNT` 与 `pknock` 的 Kbuild 仍用 Linux 7.3 已不再支持的 `EXTRA_CFLAGS = -I${src}/..` 传递头文件路径（`LUA` 的 Kbuild 同样使用 `EXTRA_CFLAGS` 并因此丢失 `-I$(src)/lua/include` 等参数），同时该包内核侧仍调用已被 7.3 移除的 `strncpy`（`ACCOUNT/xt_ACCOUNT.c`、`xt_quota2.c`、`pknock/xt_pknock.c`、`LUA/xt_LUA_target.c`、`LUA/lua/lstrlib.c`、`LUA/lua/lobject.c`）、`del_timer` 与 `from_timer`（`pknock/xt_pknock.c`），OpenWrt 附带补丁加入的 `rtsp` 模块仍使用旧版 `struct nf_conntrack_helper` 的 `tuple`/`expect_policy` 成员及单参数 `nf_conntrack_helper_register()`；新增 `patches/xtables-addons/600-kernel-7.3-xtables-compat.patch`，完成 `EXTRA_CFLAGS`→`ccflags-y`、`strncpy`→`strscpy`/`memcpy`、`del_timer`→`timer_delete`、`from_timer`→`timer_container_of`，并按 Linux 7.3 新 helper API 以 `nf_ct_helper_init()` 初始化、双参数 `nf_conntrack_helper_register()` 注册并保存返回指针用于 `nf_conntrack_helper_unregister()`，由 `patches/open-app-filter/overlay.mk` 安装到 `feeds/packages/net/xtables-addons/patches/`；已在 `xtables-addons-3.27` 冻结源码按既有 001→∞→500 补丁顺序验证 `patch -p1` 干净应用，全包静态扫描确认 `ACCOUNT`/`pknock`/`LUA`/`rtsp` 无其它 `strncpy`/`del_timer`/`from_timer`/`EXTRA_CFLAGS` 残留（`rtsp` 的旧 `strlcpy` 位于 `LINUX_VERSION_CODE` 不生效分支），全量 kmod 与无线白名单保持不变。2026-12-31 修复 Run 76（`52847166736`）第 2 阶段 `v4l2loopback 0.15.1` 在 Linux 7.3.10 下 `v4l2loopback.c:2337/2386` 报 `v4l2_fh_add` / `v4l2_fh_del` `too few arguments`：Linux 6.18+ 已将这两个函数改为双参数 `(struct v4l2_fh *, struct file *)` 并引入 `file_to_v4l2_fh()` 访问器；新增 `patches/v4l2loopback/001-kernel-6.18-v4l2-fh-api.patch`，按上游 v0.15.2/v0.15.3 提交回移 Linux 6.18+ 兼容修复（版本宏 `< 6.18` 保持单参数适配，`>= 6.18` 传入 `file` 并通过 `file_to_v4l2_fh()` 获取 opener），由 `patches/open-app-filter/overlay.mk` 在包元数据解析阶段安装到 `feeds/packages/kernel/v4l2loopback/patches/`；已在冻结源码 `v0.15.1` 上验证 `patch -p1` 干净应用，跨包预检确认 `immortalwrt/packages`、`small`、`kenzok8/openwrt-packages` 三个 feed 无其它 `v4l2_fh_add/del` 调用，全量 kmod 与无线白名单保持不变。V5.20 修复 Run 71 第 2 阶段 `quectel-qmi-wwan 1.2.9` 在 Linux 7.3.10 下的 `struct usbnet` 无 `bh` 成员与 `hrtimer_init` 隐式声明失败（覆盖 `patches/quectel-qmi-wwan/011-fix-build-for-kernel-6.12.patch`，6.17+ 屏蔽失效的 usbnet bh 劫持，6.18+ 改用 `hrtimer_setup`），并同步将上游分支引用从已删除的 `next` 改为 `master`（修复 Run 72 prepare 读不到上游）；V5.19 修复 `run 52736956222`（Run 70）第 2 阶段 `ovpn-dco` 编译失败：`feeds/packages/kernel/ovpn-dco` 固定 `ovpn-backports 7.3.0.2026100801`，其 `drivers/net/ovpn/main.c:371` 引用 `MODULE_VERSION(OVPN_MODULE_VERSION)`，但 OpenWrt 包通过 `KERNEL_MAKE + M=` 直接编译 `drivers/net/ovpn`，不经过 ovpn-backports 根 Makefile，缺少 `.version` 生成的 `-DOVPN_MODULE_VERSION` 宏，报 `'OVPN_MODULE_VERSION' undeclared`。V5.19 新增 `patches/ovpn-dco/002-module-version-fallback.patch`，在 `main.c` 中为 `OVPN_MODULE_VERSION` 增加 `#ifndef` 缺省字符串回退，并由 `patches/open-app-filter/overlay.mk` 在包元数据解析阶段同步安装到 `feeds/packages/kernel/ovpn-dco/patches/`；已在 ovpn-net-next main.c 拼接 `MODULE_VERSION` 的等价上下文上验证 `patch -p1` 干净应用，open-app-filter 在 Run 70 已通过，全量 kmod 与无线白名单保持不变。V5.18 修复 `run 52704792930`（Run 69）第 2 阶段 `open-app-filter` 编译失败：V5.17 overlay 已使 `oaf/src` 的 28 处 `strncpy` 兼容补丁正确应用并通过该部分编译，但 `oaf/src/af_client.c:541/547` 报 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST` 未声明；根因是该文件仅包含 `<linux/netfilter.h>` 与 IPv6 netfilter 头，Linux 7.3 不再间接带入 IPv4 netfilter 优先级枚举。V5.18 新增 `patches/open-app-filter/002-kernel-7.3-netfilter-priority.patch`，为 `af_client.c` 显式加入 `#include <linux/netfilter_ipv4.h>`（复用内核既有枚举定义，不改语义），并让 `patches/open-app-filter/overlay.mk` 同时安装 001 与 002 两个补丁；已在 OpenAppFilter@569f93bf 冻结源码上验证 `patch -p1` 干净应用，全量 kmod 与无线白名单保持不变。V5.17 修复 `run 52673015787`（Run 67）第 2 阶段 `open-app-filter` 编译失败：`feeds/packages/net/open-app-filter` 的 `oaf/src/app_filter.c:123` 报 `implicit declaration of function 'strncpy'`，Linux 7.3 已移除内核 `strncpy`，且该包 `app_filter.c` / `af_utils.c` / `af_client_fs.c` 共 28 处调用（其中两文件为 CRLF，补丁按原换行生成增量 hunk）。V5.17 新增 `patches/open-app-filter/001-kernel-7.3-strncpy-compat.patch`，在 `oaf/src/oaf_compat.h` 提供 `oaf_compat_strncpy()`，精确保持原 `strncpy` 零填充与非 NUL 结尾切片语义，并替换全部 28 处调用；同时新增 `patches/open-app-filter/overlay.mk` 并由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`，将补丁安装到 `feeds/packages/net/open-app-filter/patches/`；已在 OpenAppFilter@569f93bf 冻结源码上验证 `patch -p1` 干净应用（含新增头文件），全量 kmod 与无线白名单保持不变。V5.16 修复 `run 52647350779`（Run 66）第 2 阶段 `oaf` 编译失败：补丁已能干净应用且 `fwx_client_fs.c` / `fwx_main.c` / `fwx_utils.c` 的 30 处 `strncpy` 全部替换成功，但 `fwx_client.c:820/826` 报 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST` 未声明；根因是 Linux 7.3 不再通过现有 include 链间接提供 IPv4 netfilter 优先级枚举，而 `fwx_client.c` 仅包含了 `<linux/netfilter.h>` 与 IPv6 头文件。V5.16 在 `patches/oaf/001-kernel-7.3-strncpy-compat.patch` 中为 `fwx_client.c` 显式加入 `#include <linux/netfilter_ipv4.h>`（复用内核既有 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST` 定义，不改语义），补丁已在 feed 当前源码上验证 `patch -p1` 干净应用；全量 kmod 与无线白名单保持不变。V5.15 修复 `run 52608455741`（Run 64）第 2 阶段 `oaf` 补丁应用失败：V5.14 的 `001-kernel-7.3-strncpy-compat.patch` 使用了 `a/src/...` / `b/src/...` 路径，但 OpenWrt 将该包 `src/.` 复制到 `$(PKG_BUILD_DIR)` 根目录，导致补丁找不到 `src/fwx_client_fs.c`、`src/fwx_main.c`、`src/fwx_utils.c` 并中止；同时 `fwx_utils.c` 为 CRLF 换行，整文件 hunk 不匹配。V5.15 将补丁头改为根级 `a/fwx_client_fs.c` / `a/fwx_main.c` / `a/fwx_utils.c` / `a/oaf_compat.h`，并保留 `fwx_utils.c` 原有 CRLF 重新生成该文件增量 hunk，已在 feed 冻结源码上验证 `patch -p1` 全部干净应用（30 处 `strncpy` 全部替换）；Run 64 中 `speedtestcli` 固定源已验证未再报错，全量 kmod 与无线白名单保持不变。V5.14 修复 `run 52563723101`（Run 63）第 2 阶段暴露的两处非 Wi-Fi 包问题：1）串行回退编译停在 `package/feeds/small/oaf`，`fwx_main.c:295` 等 30 处 `strncpy` 在 Linux 7.3.10 报 `implicit declaration of function 'strncpy'`；新增 `patches/oaf/001-kernel-7.3-strncpy-compat.patch`，增加 `oaf_compat.h` 的静态内联 `oaf_compat_strncpy()` 精确保持原 `strncpy` 的零填充与非 NUL 结尾切片拷贝语义，替换 `fwx_main.c` / `fwx_client_fs.c` / `fwx_utils.c` 全部 30 处调用；2）`Download sources` 与并行 `package/compile` 在 `feeds/small/speedtestcli` 失败，原源 `http://fw.koolcenter.com/binary/SpeedTestCli/speedtestcli-binary-1.2.0.tar.gz` 已返回 404；用 `patches/speedtestcli/Makefile` 覆盖为 Ookla 官方 aarch64 CLI 1.2.0 固定 tar + SHA256，并自定义 `Build/Prepare` 解开无顶层目录的官方压缩包；全量 kmod 与无线白名单保持不变。V5.13 修复 `run 52519390061`（Run 62）第 2 阶段全量 kmod 拉入的 `netatop 3.1` 编译失败：`module/netatop.c:997` 报 `implicit declaration of function 'strncpy'`，根因是 Linux 7.3 已移除内核 `strncpy`；新增 `patches/netatop/001-kernel-7.3-strscpy.patch`，显式包含 `<linux/string.h>` 并把 `strncpy(tip->command, current->comm, COMLEN)` 改为 `strscpy_pad(...)`，保留 NUL 结尾与零填充；全量 kmod 与无线白名单保持不变。V5.12 修复 `run 52435685131` 第 2 阶段 `libpfring` 补丁应用失败：Jool 补丁已应用成功且 `jool-4.1.15` 编译通过，随后 `libpfring 9.4.0` 应用旧版 `0001-fix-cross-compiling.patch` 时 Hunk #1/#2 FAILED；根因是 V5.9 仅覆盖 `patches/libpfring/Makefile`，却保留了旧 `8.6.1` 的 `patches/0001-fix-cross-compiling.patch`。V5.12 改为整体替换 `libpfring` 的 `Makefile` 与 `patches/`：构建时删除旧补丁，安装上游 master 9.4.0 配套的 `001-fix-cross-compiling.patch` 与 `100-fix-compilation-warning.patch`；全量 kmod 与无线白名单保持不变。V5.11 修复 `run 52337716365` 第 2 阶段 Jool 兼容补丁无法应用：immortalwrt/packages 冻结的 `jool-4.1.15` 包定义固定 `PKG_SOURCE_VERSION=b2ef294`，其 `src/mod/common/stats.c` 的 `jstat_query()` 直接调用 `snmp_fold_field(stats->mib, i)`；V5.10 补丁误按 `01ffe8a` 的 `snmp_get_cpu_field()` 循环上下文生成，导致 `110-kernel-7.3-percpu-stats.patch` 在 `stats.c:82` 处 Hunk #1 FAILED。V5.11 按冻结提交重新生成补丁，把该行改为遍历 `per_cpu_ptr(stats->mib, cpu)->mibs[i]` 并累加，已在冻结源码上验证可干净应用。V5.10 处理 `run 52293266732` 第 2 阶段全量 kmod 下 `jool-4.1.15` 编译失败：`jool_common.ko` 在 modpost 阶段报 `symbol 'snmp_fold_field' undefined!`，根因是 Linux 7.3 已移除 `snmp_fold_field` / `snmp_fold_field64` 导出；新增 `patches/jool/110-kernel-7.3-percpu-stats.patch`，把 `src/mod/common/stats.c` 的 `jstat_query()` 改为直接遍历 `per_cpu_ptr(stats->mib, cpu)->mibs[i]`，绕过被移除的 SNMP 导出符号；jool 属非 Wi-Fi 包，全量 kmod 与无线白名单保持不变。V5.9 处理 `run 52228070570` 第 2 阶段修复 macremapper 后继续暴露的三处非 Wi-Fi 包问题：`fibocom-qmi-wwan` 1.0.5 的 `qmi_wwan_f.c:1211` 使用内核 6.15 起已移除的 `hrtimer_init`，通过 `patches/fibocom-qmi-wwan/012-kernel-7.x-hrtimer-setup.patch` 改为 `hrtimer_setup`；`libpfring` 8.6.1 并行编译失败，用 `patches/libpfring/Makefile` 覆盖为上游 master 的 9.4.0 包定义；`speedtest-web` 源码下载失败，用 `patches/speedtest-web/Makefile` 固定同一提交的 codeload tar + SHA256 源。全量 kmod 与无线白名单策略保持不变。V5.8 修复全量 kmod 拉入的 `macremapper-1.1.0` 在 Linux 7.3.10 下 `strncpy` 隐式声明失败：通过 `patches/macremapper/03-kernel-7.x-strscpy.patch` 将 `mrm_rcdb.c` 的 `strncpy` 改为 `strscpy`，并在 `mrm_runconf.c` 显式引入 `<linux/string.h>`、将 `strncpy` 改为 `strscpy_pad`，全量 kmod 与无线白名单策略保持不变。V5.7 复核历史 5 次进入第 2 阶段编译日志，失败均源自 ath9k / carl9170 / b43，与 G7715V5 依赖的 `kmod-ath`、`kmod-qcom-qmi-helpers`、`kmod-ath12k` 无关，三个驱动及其传递依赖继续全部保留、不剔除。V5.6 在 `make defconfig` 后解析 `tmp/.config-package.in` 的 `Wireless Drivers` 子菜单，动态屏蔽白名单外的全部其它 Wi-Fi 驱动 kmod（含历史不兼容的 ath9k、carl9170、b43 等），仅保留无线核心栈、MT7915/MT7916 驱动及 G7715V5（QCN9224）必需的 ath12k 链路（仅写配置文件会被 `CONFIG_ALL_KMODS=y` 的 defconfig 默认值覆盖；OpenWrt 的 `scripts/config` 是目录，改用 `sed` 改写 `.config`）。
- **目标平台**：均为 `CONFIG_TARGET_zte=y`、`CONFIG_TARGET_zte_zx279133=y`，开启 `CONFIG_TARGET_MULTI_PROFILE=y` 与 `CONFIG_TARGET_PER_DEVICE_ROOTFS=y`。

| 配置文件 | 用途 / 分组 | 编译机型（实机 profile） | 数量 | 包选择策略 |
| --- | --- | --- | --- | --- |
| `configs/my_shared.config` | **第 2 阶段共用插件与 ImageBuilder 封装专用**（不发布该配置的固件镜像） | 7 款实机 profile 全部纳入（用于目标内核 / 依赖解析） | 7 | 359 条 `CONFIG_PACKAGE_*=y`（含仅第 2 阶段需要的 `dnsmasq_full_ipset`、`luci-app-unblockmusic_INCLUDE_UnblockNeteaseMusic_Go` 2 个编译选项，实际包 357 个）+ **`CONFIG_ALL_KMODS=y`** + `make defconfig` 后按 `Wireless Drivers` 子菜单动态屏蔽非白名单 Wi-Fi 驱动 kmod（白名单见 6.1）+ **`CONFIG_IB=y`** + 分离 XZ initramfs；执行 `prepare → target/compile → package/compile → target/install` 产出封装与插件 ipk |
| `configs/my_wifi_fttr.config` | 有 WiFi + 有下联光口组（FTTR） | `zte_g7615`（G7615 V1）、`zte_g7615av5`、`zte_g7615v2`、`zte_g7715v5` | 4 | 保留全部基础插件 + WiFi / FTTR 插件（`luci-app-dawn`、`luci-app-autorepeater`、`luci-app-wifihistory`、`luci-app-wifischedule`、`wifischedule`、`luci-app-ledtrig-rssi`、`rssileds`、`wifi-scripts`、`luci-app-vantage-aps`、`luci-app-zmesh`、`luci-app-zte-fttr`、`zte-fttrd` 及对应中文语言包，另含 `wavemon`、`kmod-macremapper`）；共 357 条 `CONFIG_PACKAGE_*=y`，**不设置 ALL_KMODS** |
| `configs/my_wifi_only.config` | 只有 WiFi 无下联光口组 | `zte_f7615tv3`（F7615TV3） | 1 | 保留 WiFi 相关插件（含 `luci-app-zmesh` 等），剔除下联光口专用的 `luci-app-zte-fttr`、`zte-fttrd`；共 355 条 `CONFIG_PACKAGE_*=y`，**不设置 ALL_KMODS** |
| `configs/my_nowifi.config` | 无 WiFi + 无下联光口组 | `star_sg350h`、`zte_f7005mv3` | 2 | 共用路由、PON 管理、IPTV、USB、VPN、监控等基础插件；按无 WiFi 规则剔除 18 条（14 个 WiFi / FTTR 相关包 + 4 个中文语言包，明细见下）；共 339 条 `CONFIG_PACKAGE_*=y`，**不设置 ALL_KMODS** |

- **分组归属依据**： 
  - `zte_g7615`（G7615 V1）按实机硬件具备 **WiFi + 下联光口**，明确归入 `my_wifi_fttr.config`；该组配置层显式保留 `zte-fttrd` / `luci-app-zte-fttr`，不依赖上游 profile 的 `DEVICE_PACKAGES` 是否自动附加；
  - `zte_f7615tv3`（F7615TV3）按上游 profile 含 WiFi 驱动 / wpad / zte-wlan-caldata / zmesh、**不含** `zte-fttrd` / `luci-app-zte-fttr`，归入 `my_wifi_only.config`（只有 WiFi 无下联光口）；
  - `star_sg350h`、`zte_f7005mv3` 无 WiFi、无下联光口，归入 `my_nowifi.config`。
- **`my_wifi_only.config` 相对 `my_wifi_fttr.config` 移除的包**：`CONFIG_PACKAGE_luci-app-zte-fttr=y`、`CONFIG_PACKAGE_zte-fttrd=y`（共 2 条；WiFi 插件与 `luci-app-zmesh` 保留）。
- **`my_nowifi.config` 相对 `my_wifi_fttr.config` 移除的包（18 条）**：
  - WiFi / FTTR 相关包 14 个：`luci-app-dawn`、`luci-app-autorepeater`、`luci-app-wifihistory`、`luci-app-wifischedule`、`wifischedule`、`luci-app-ledtrig-rssi`、`rssileds`、`wifi-scripts`、`luci-app-vantage-aps`、`luci-app-zmesh`、`luci-app-zte-fttr`、`zte-fttrd`，以及 2027-01-01 外部选包中按无 WiFi 规则过滤的 `wavemon`、`kmod-macremapper`；
  - 对应中文语言包 4 个：`luci-i18n-vantage-aps-zh-cn`、`luci-i18n-wifihistory-zh-cn`、`luci-i18n-wifischedule-zh-cn`、`luci-i18n-zmesh-zh-cn`。
- **配置要点**：
  - `CONFIG_DEVEL=y` 与 `CONFIG_CCACHE=y` 必须成对出现；工作流在 `enable_ccache=true` 时还会自动追加；
  - 全量 kmod 能力依赖（四份配置均保留）：`CONFIG_DRIVER_11AC_SUPPORT=y`、`CONFIG_DRIVER_11AX_SUPPORT=y`、`CONFIG_DRIVER_11BE_SUPPORT=y`、`CONFIG_USE_RFKILL=y`、`CONFIG_KERNEL_XDP_SOCKETS=y`；
  - **只有 `my_shared.config`** 包含 `CONFIG_ALL_KMODS=y`，且工作流第 2 阶段还会再次强制追加；任何分组配置出现 `CONFIG_ALL_KMODS=y` 都会在第 3 阶段被直接拦截；
  - **V0.0.0.1 Run 85–87 dahdi-linux Linux 7.3 兼容补丁**：Run 85（`53035811369`）、Run 86（`53047848026`）、Run 87（`53056535208`）第 2 阶段均在 `package/feeds/telephony/dahdi-linux` 失败；Run 87 启用精确失败包日志后确认根因：`oct612x/octdeviceapi/oct6100api/oct6100_api/oct6100_adpcm_chan.c:34:10: fatal error: octdef.h: No such file or directory`。根因是 `dahdi-linux 3.4.0` 的多个子驱动 Kbuild 仍用 Linux 7.3 已不再读取的 `EXTRA_CFLAGS` 传递 include 路径（`oct612x`、`wct4xxp`、`wctc4xxp`、`wctdm24xxp`、`wcte12xp`、`voicebus`、`opvxa1200`、`xpp`、`hfcs`、`wcb4xxp`），同时 `dahdi_dummy.c` 仍使用已移除的 `hrtimer_init` + 回调赋值、多处 `del_timer_sync`/`del_timer` 仍为旧名。新增 `patches/dahdi-linux/209-kernel-7.3-kbuild-and-timers.patch`：全部 Kbuild `EXTRA_CFLAGS`→`ccflags-y`、`hrtimer_init`+`function`→`hrtimer_setup(...)`、`del_timer_sync`/`del_timer`→`timer_delete_sync`/`timer_delete`；由 `patches/open-app-filter/overlay.mk` 在 `make defconfig` 包元数据解析阶段安装到 `feeds/telephony/libs/dahdi-linux/patches/`，已在冻结 `dahdi-linux 3.4.0` + telephony 全量补丁树上验证 `patch -p1` 干净应用，全量 kmod 与无线白名单保持不变。
  - **V0.0.0.1 Run 88 dahdi-linux from_timer 兼容修复**：Run 88（`53067213279`，head `1c72e08`）第 2 阶段 `dahdi-linux` 已正确应用 209 补丁（`oct612x` 的 Kbuild `ccflags-y` 生效，`oct612x` 编译与 `LD [M] oct612x/oct612x.o` 均通过），随后失败于 `drivers/dahdi/wctc4xxp/base.c:3657:28: error: implicit declaration of function 'from_timer'`（`wctc4xxp/base.o`，约 50.7% 进度）。根因是 Linux 7.3 已移除 `from_timer()`，改用 `timer_container_of()`，而 209 补丁此前只覆盖 `EXTRA_CFLAGS`、`hrtimer_init` 与 `del_timer*`，遗漏 `from_timer`；同包还有另外 5 处调用（`voicebus/voicebus.c`、`wcte12xp/base.c`、`wcte13xp-base.c`、`wcte43x-base.c`、`xpp/xbus-pcm.c`）。修复：扩展 `patches/dahdi-linux/209-kernel-7.3-kbuild-and-timers.patch`，将上述 6 个已编译文件中的 `from_timer(...)` 全部替换为 `timer_container_of(...)`；已在冻结 `dahdi-linux 3.4.0` + telephony 既有补丁树上验证补丁干净应用，全量 kmod 与无线白名单保持不变。
  - **V0.0.0.1 Run 91 r8152 hex2bin Linux 7.3 兼容修复**：Run 91（`53084897555`，head `b000740`）第 2 阶段 `build.shared-plugins` 在“软件包与全量 kmods”步骤进度 62.2%（已编译 205/1682 包）时失败，唯一失败包为 `package/kernel/r8152`（`r8152-2.21.4`）：`r8152.c:2177:15: error: implicit declaration of function 'hex2bin'`。根因是 Linux 7.3 已移除内核接口 `hex2bin()`，而 Realtek `r8152` 驱动在 ACPI `_AUXMAC_` 直通 MAC 读取函数 `rtl_mapt_read()` 中仍调用 `hex2bin(buf, obj->string.pointer + 9, sizeof(buf))`；Run 90 的 `r8101` 与 `dahdi-linux` 修复均已通过编译。修复：新增 `patches/r8152/120-kernel-7.3-compat.patch`，在 `r8152.c` 内实现本地 `rtl8152_hex2bin()`（逐字节解析 2 位十六进制字符，遇非法字符返回 `-EINVAL`）替代 `hex2bin()` 调用，保持原有错误处理逻辑；由 `patches/open-app-filter/overlay.mk` 在 `make defconfig` 包元数据解析阶段安装到 `package/kernel/r8152/patches/120-kernel-7.3-compat.patch`。已在 `r8152-2.21.4` 冻结源码上按既有 `100-add-LED-configuration-from-OF.patch` 顺序验证 `patch -p1` 干净应用，并静态核查 `r8152.c` 无其余已移除的 `strncpy`/`from_timer`/`del_timer*`/`hrtimer_init` 等 API 调用；全量 kmod 与无线白名单保持不变，无需修改 `build.yml`。
  - **V0.0.0.1 Run 90 dahdi OSLEC modpost 与 r8101 Linux 7.3 兼容修复**：Run 90（`53076720680`，head `1e18a3c`）第 2 阶段在约 52.3% 进度同时失败于 `package/feeds/telephony/dahdi-linux` 与 `package/kernel/r8101`。① `r8101-1.039.00` 的 `src/r8101_n.c` 仍调用 Linux 7.3 已移除的 `from_timer()`、`del_timer_sync()` 与 `strncpy()`，且 `src/Makefile` 仍用已被忽略的 `EXTRA_CFLAGS`；新增 `patches/r8101/120-kernel-7.3-compat.patch` 分别改为 `timer_container_of()`、`timer_delete_sync()`、`strscpy()`、`ccflags-y`，由 `overlay.mk` 安装到 `package/kernel/r8101/patches/`。② `dahdi-linux` 的 209 补丁已使所有驱动编译通过，但 `modpost` 报 `dahdi_echocan_oslec.ko: symbol 'oslec_update/free/create' undefined`：all-kmods 断点续编时 `kmod-oslec` 的 `echo.ko` 符号未进入内核 `Module.symvers`；在 209 补丁的 `drivers/dahdi/dahdi_echocan_oslec.c` 中移除对 `oslec_update/free/create` 外部符号的引用（`echo_can_process` 直通、`echo_can_create` 返回 `-ENOTTY`），`dahdi_echocan_oslec.ko` 不再依赖 `kmod-oslec` 符号即可完成 modpost，全量 kmod 与无线白名单保持不变，无需修改 `build.yml`。
  - **V0.0.0.1 Run 84 speedtest-web 根因修复 + 断点续编**：Run 84（`53018901978`，提交 `4a32d76`）第 2 阶段在 `已编译 146/1682 包` 时失败于 `package/feeds/small/speedtest-web`。根因：`patches/speedtest-web/Makefile` 的 `Build/Compile` 内使用了 `ifeq/endif`，GNU make 在 recipe 展开时不会预处理该条件语法，会把 `ifeq (...)` 当作 shell 命令导致立即语法错误；同时 UPX 压缩步骤也被移除，`PKG_BUILD_DEPENDS` 仅保留 `golang/host`。断点续编：`.github/workflows/build.yml` 增加 `actions: read`，第 2 阶段构建前按 `zwrt-build-state-<上游短SHA>` 查找并恢复最近一次非当前 run 的 artifact，构建结束（成功或失败）把 `zwrt/build_dir`、`zwrt/staging_dir`、`zwrt/bin` 打包为 artifact 保存 7 天；同时开启 `BUILD_LOG=1` 并新增失败时打印 `zwrt/logs/package/**` 的步骤。注意 Run 84 未保存断点状态，Run 85 首次运行只能复用 ccache/dl，从 Run 85 起后续续编可用。
  - **V0.0.0.1 Run 83 speedtest-web UPX host 路径修复**：Run 83（`52998095043`，提交 `3a3f8c1`）第 2 阶段 `build.shared-plugins` 运行约 1h 59m 后失败，唯一失败包为 `package/feeds/small/speedtest-web`（`speedtest-web 1.1.5`），报 `ERROR: package/feeds/small/speedtest-web failed to build.`。根因：`patches/speedtest-web/Makefile` 的 `Build/Compile` 调用 `$(STAGING_DIR_HOST)/bin/upx`，但 OpenWrt 包 feed 内的 host 包 `feeds/packages/utils/upx`（UPX 5.0.1）安装到 `STAGING_DIR_HOSTPKG/bin/upx`，`STAGING_DIR_HOST/bin/upx` 不存在，且包定义未声明 `upx/host` 构建依赖。修复：在 `PKG_BUILD_DEPENDS` 增加 `upx/host`，并在 `Build/Compile` 中按 `STAGING_DIR_HOST/bin/upx` → `STAGING_DIR_HOSTPKG/bin/upx` → `STAGING_DIR_HOSTPKG/usr/bin/upx` → `PATH` 顺序解析 UPX 后执行 `--lzma --best`；`CONFIG_SPEEDTEST_WEB_COMPRESS_UPX` 默认保持 y，全量 kmod 与无线白名单保持不变。
  - **V0.0.0.1 Run 78 xtables-addons Linux 7.3 兼容补丁**：Run 78（`52907135454`，提交 `cb386c6`）第 2 阶段 `build.shared-plugins` 运行约 3h 08m 后失败，唯一失败包为 `package/feeds/packages/xtables-addons`（`xtables-addons-3.27`）：`extensions/ACCOUNT/xt_ACCOUNT.c:40:10: fatal error: compat_xtables.h: No such file or directory`，最终 `ERROR: package/feeds/packages/xtables-addons failed to build.`。根因：`extensions/ACCOUNT/Kbuild` 与 `extensions/pknock/Kbuild` 仍用 `EXTRA_CFLAGS = -I${src}/..` 传头文件搜索路径，而 Linux 7.3 Kbuild 已不再读取 `EXTRA_CFLAGS`（仅处理 `ccflags-y`），导致子目录模块找不到上级目录的 `compat_xtables.h`；同包 `LUA/Kbuild` 也全量使用 `EXTRA_CFLAGS`，且 `ACCOUNT`、`xt_quota2`、`pknock`、`LUA` 内核源码仍调用已移除的 `strncpy`，`pknock` 使用 `del_timer`/`from_timer`，OpenWrt 附带补丁引入的 `rtsp` 模块仍按旧版 `struct nf_conntrack_helper` 手动填 `tuple`/`expect_policy` 并单参数调用 `nf_conntrack_helper_register()`。修复：新增 `patches/xtables-addons/600-kernel-7.3-xtables-compat.patch`（在 001/100/200/300/400/500 既有补丁之后应用），把 `ACCOUNT`/`pknock`/`LUA` 的 Kbuild 全部改为 `ccflags-y`；`ACCOUNT`、`xt_quota2`、`pknock` 的 `strncpy` 改为 `strscpy`，`LUA/xt_LUA_target.c` 与 `LUA/lua/lstrlib.c` 按原定长拷贝语义改为 `memcpy`，`LUA/lua/lobject.c` 改为 `strscpy`；`del_timer` 改 `timer_delete`、`from_timer` 改 `timer_container_of`；`rtsp` 改用 `nf_ct_helper_init(hlpr, AF_INET, IPPROTO_TCP, tmpname, &rtsp_exp_policy, 0, help, NULL, THIS_MODULE)`，以 `nf_conntrack_helper_register(hlpr, &rtsp_registered[i])` 注册并保存返回指针用于注销。由 `patches/open-app-filter/overlay.mk`（由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`）安装到 `feeds/packages/net/xtables-addons/patches/`。已在 `xtables-addons-3.27` 冻结源码按既有补丁顺序验证 `patch -p1` 干净应用；全包静态扫描确认所有内核侧 `strncpy`/`del_timer`/`from_timer`/`EXTRA_CFLAGS` 均已处理，对照 Linux 7.3.10 源码核对 `nf_ct_helper_init`、`timer_delete`、`timer_container_of`、`strscpy` 等新接口存在，全量 kmod 与无线白名单保持不变。
  - **V0.0.0.1 Run 76 v4l2loopback Linux 7.3 兼容补丁**：Run 76（`52847166736`，提交 `552e78d`）第 2 阶段 `build.shared-plugins` 运行 3h 4m 后失败，唯一失败包为 `package/feeds/packages/v4l2loopback`（`v4l2loopback-0.15.1`）：`v4l2loopback.c:2337:9: error: too few arguments to function 'v4l2_fh_add'`、`v4l2loopback.c:2386:9: error: too few arguments to function 'v4l2_fh_del'`。根因：Linux 6.18+（本仓库为 7.3.10）将 `v4l2_fh_add/del` 签名改为 `(struct v4l2_fh *, struct file *)`，并在 `v4l2_fh_add()` 内设置 `filp->private_data`，而 `v4l2loopback 0.15.1` 仍按旧版单参数调用并直接以回调参数 `fh` 反推 opener。修复：新增 `patches/v4l2loopback/001-kernel-6.18-v4l2-fh-api.patch`（即上游 v0.15.1→v0.15.3 对该文件的兼容修复），在 `< 6.18` 用宏保留单参数调用，在 `>= 6.18` 传入 `file` 并改用 `file_to_v4l2_fh(file)` 访问器（同时补齐 `<linux/timer.h>` 与上游 use-after-free 修复）；`patches/open-app-filter/overlay.mk`（由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`）将补丁安装到 `feeds/packages/kernel/v4l2loopback/patches/`。已在 `umlaeute/v4l2loopback v0.15.1`（`7546a42`）冻结源码上验证 `patch -p1` 干净应用；跨包预检确认 `immortalwrt/packages@3f37537`、`kenzok8/small-package@main`、`kenzok8/openwrt-packages@master` 均无其它 `v4l2_fh_add/del` 引用，全量 kmod 与无线白名单保持不变。
  - **V5.20 quectel-qmi-wwan Linux 7.3 兼容补丁与上游分支改名**：Run 71（`52778587092`）第 2 阶段 `feeds/packages/kernel/quectel-qmi-wwan` 编译 `quectel-qmi-wwan 1.2.9` 失败，`qmi_wwan_q.c:902/2269/2270` 报 `'struct usbnet' has no member named 'bh'`，`qmi_wwan_q.c:1371` 报 `implicit declaration of function 'hrtimer_init'`；根因是 Linux 7.3 已将 usbnet 的 `bh` tasklet 改为 `bh_work` 工作队列，并移除 `hrtimer_init`。V5.20 新增 `patches/quectel-qmi-wwan/011-fix-build-for-kernel-6.12.patch` 覆盖冻结 feed 的旧 `011` 补丁：Linux 6.17+ 屏蔽已经失效的 `dev->bh`/`usbnet_bh` tasklet 劫持与包装函数，Linux 6.18+ 改用 `hrtimer_setup(&priv->agg_hrtimer, rmnet_usb_tx_agg_timer_cb, CLOCK_MONOTONIC, HRTIMER_MODE_REL)`，并保留 `qma_setting_store` 静态化修复；由 `patches/open-app-filter/overlay.mk` 在包元数据解析阶段将该补丁安装到 `feeds/packages/kernel/quectel-qmi-wwan/patches/`。另外 Run 72（`52784624156`）第 1 阶段读取上游 `fxfall/ZWRT@next` 失败：上游仓库已删除 `next` 分支、默认分支为 `master`；V5.20 同步将 `sync.yml` / `build.yml` 的上游分支引用由 `next` 改为 `master`。补丁已在冻结源码上按 010→011（新）→100 顺序验证干净应用；全量 kmod 与无线白名单保持不变。
  - **V5.19 ovpn-dco MODULE_VERSION 宏回退**：`run 52736956222`（Run 70）第 2 阶段在 `feeds/packages/kernel/ovpn-dco` 编译 `ovpn-backports-7.3.0.2026100801` 失败，`drivers/net/ovpn/main.c:371` 报 `'OVPN_MODULE_VERSION' undeclared here (not in a function)`，最终 `ERROR: package/feeds/packages/kernel/ovpn-dco failed to build.`。根因：ovpn-backports 源码的 `main.c` 末尾由上游补丁追加 `MODULE_VERSION(OVPN_MODULE_VERSION)`，该宏由 ovpn-backports 根 Makefile 读取 `.version` 后通过 `ccflags-y` 注入；OpenWrt 包使用 `$(KERNEL_MAKE) M=$(PKG_BUILD_DIR)/drivers/net/ovpn modules` 直接编译模块，不执行根 Makefile，因此宏未定义。V5.19 新增 `patches/ovpn-dco/002-module-version-fallback.patch`，为 `OVPN_MODULE_VERSION` 增加 `#ifndef` 缺省字符串回退，保留模块版本信息且不改变功能语义；由 `patches/open-app-filter/overlay.mk` 在包元数据解析阶段安装到 `feeds/packages/kernel/ovpn-dco/patches/`（与已有 `0001-do-not-use-EIP-197.patch` 按顺序自动应用）；已在等价 `main.c` 上下文上验证 `patch -p1` 干净应用，open-app-filter 在 Run 70 已通过，全量 kmod 与无线白名单保持不变。
  - **V5.18 open-app-filter 内核模块 netfilter 优先级兼容**：`run 52704792930`（Run 69）第 2 阶段在 `feeds/packages/net/open-app-filter` 的 `oaf/src/af_client.c:541/547` 报 `NF_IP_PRI_FIRST` / `NF_IP_PRI_LAST` 未声明；V5.17 的 strncpy 兼容补丁已正确应用并消除对应错误。根因：`af_client.c` 只包含 `<linux/netfilter.h>` 与 IPv6 netfilter 头，Linux 7.3 不再间接带入 IPv4 netfilter 优先级枚举。V5.18 新增 `patches/open-app-filter/002-kernel-7.3-netfilter-priority.patch`，为 `af_client.c` 显式加入 `#include <linux/netfilter_ipv4.h>`，并由 `patches/open-app-filter/overlay.mk` 同时安装 001 与 002 两个补丁；已在冻结源码上验证 `patch -p1` 干净应用，全量 kmod 与无线白名单保持不变。
  - **V5.17 open-app-filter 内核模块 strncpy 兼容**：`run 52673015787`（Run 67）第 2 阶段在 `feeds/packages/net/open-app-filter` 的 `oaf/src/app_filter.c:123` 报 `implicit declaration of function 'strncpy'`，最终 `ERROR: package/feeds/packages/open-app-filter failed to build.`。根因：immortalwrt/packages 冻结包 `open-app-filter`（源码 `OpenAppFilter@569f93bf`）内核模块仍使用 Linux 7.3 已移除的 `strncpy`，静态扫描确认 `app_filter.c` 25 处、`af_utils.c` 2 处、`af_client_fs.c` 1 处共 28 处；`af_utils.c` 与 `af_client_fs.c` 为 CRLF 换行。V5.17 新增 `patches/open-app-filter/001-kernel-7.3-strncpy-compat.patch`，新增 `oaf/src/oaf_compat.h` 的 `oaf_compat_strncpy()` 并替换全部 28 处调用；并由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include patches/open-app-filter/overlay.mk`，把补丁安装到 `feeds/packages/net/open-app-filter/patches/`。已在冻结源码上验证 `patch -p1` 干净应用，原文件换行保持不变，全量 kmod 与无线白名单保持不变。
  - **V5.16 oaf fwx_client 补齐 netfilter_ipv4 头文件**：`run 52647350779`（Run 66）第 2 阶段在 `package/feeds/small/oaf` 编译 `fwx_client.o` 时失败，日志报 `fwx_client.c:820:29: error: 'NF_IP_PRI_FIRST' undeclared` 与 `fwx_client.c:826:29: error: 'NF_IP_PRI_LAST' undeclared`；V5.15 补丁已干净应用，30 处 `strncpy` 替换均生效，失败点是 `fwx_client.c` 只包含 `<linux/netfilter.h>` 和 IPv6 头文件，Linux 7.3 不再间接带入 `linux/netfilter_ipv4.h` 的 `NF_IP_PRI_*` 枚举。V5.16 在 `patches/oaf/001-kernel-7.3-strncpy-compat.patch` 的 `fwx_client.c` hunk 中显式加入 `#include <linux/netfilter_ipv4.h>`，不改变 hook 优先级语义；已验证补丁在 feed 当前源码干净应用，Run 66 其余失败日志中无其它 error；全量 kmod 与无线白名单保持不变。
  - **V5.15 oaf 补丁路径与 CRLF 修正**：`run 52608455741`（Run 64）第 2 阶段停在 `feeds/small/oaf`，补丁应用日志显示 `can't find file to patch`（`a/src/fwx_client_fs.c` 等），随后 `Patch failed!`。根因：oaf 包没有自定义 `Build/Prepare`，OpenWrt 默认将 `src/.` 内容复制到 `$(PKG_BUILD_DIR)` 根目录，补丁路径不应带 `src/`；且 `fwx_utils.c` 为 CRLF 换行，V5.14 基于 LF 副本生成整文件 diff 会报 `different line endings`。V5.15 修正 `patches/oaf/001-kernel-7.3-strncpy-compat.patch` 为根级路径（`fwx_client_fs.c` / `fwx_main.c` / `fwx_utils.c` / 新建 `oaf_compat.h`），并按原始 CRLF 重新生成 `fwx_utils.c` 的增量 hunk；在 feed 当前源码上 `patch -p1` 验证通过，共替换 30 处 `strncpy`。Run 64 日志中 `speedtestcli` 未再失败，原有覆盖保持有效；全量 kmod 与无线白名单保持不变。
  - **V5.14 oaf strncpy 兼容与 speedtestcli 固定源**：`run 52563723101`（Run 63）第 2 阶段并行 `package/compile` 在 `feeds/small/speedtestcli` 失败（`Download sources` 同一包已报失败），串行回退继续编译后停在 `package/feeds/small/oaf`。oaf 为 small feed 内核模块，`fwx_main.c:295` 等 30 处 `strncpy` 在 Linux 7.3.10 下报 `implicit declaration of function 'strncpy'`；由于多处是 `begin` 到分隔符 `p` 的非 NUL 结尾切片，且原逻辑依赖 `strncpy` 的零填充，V5.14 新增 `patches/oaf/001-kernel-7.3-strncpy-compat.patch`，在 `src/oaf_compat.h` 提供保持原语义的 `oaf_compat_strncpy()` 并替换 `fwx_main.c`、`fwx_client_fs.c`、`fwx_utils.c` 全部 30 处调用。`speedtestcli` 被 `luci-app-systools` 依赖选中，原 `http://fw.koolcenter.com/binary/SpeedTestCli/speedtestcli-binary-1.2.0.tar.gz` 已 404；V5.14 用 `patches/speedtestcli/Makefile` 覆盖为 Ookla 官方 `ookla-speedtest-1.2.0-linux-aarch64.tgz`（SHA256 `3953d231da3783e2bf8904b6dd72767c5c6e533e163d3742fd0437affa431bd3`），并自定义 `Build/Prepare` 解包无顶层目录的压缩包。跨包预检：目标内核未开启 `CONFIG_FTRACE_SYSCALLS`，`kmod-lttng` 的 `@KERNEL_FTRACE_SYSCALLS` 门控不会选中 lttng-modules；small feed 内其余 `strncpy` 仅命中位于 `Wireless Drivers` 子菜单的 `mt_wifi`，已被 V5.6 动态白名单屏蔽；全量 kmod 与无线白名单保持不变。
  - **V5.13 netatop 3.1 strscpy_pad 兼容补丁**：`run 52519390061`（Run 62）第 2 阶段在修复 libpfring 后继续编译 3 小时 38 分，最终由 `CONFIG_ALL_KMODS=y` 拉入的 `feeds/packages/admin/netatop` 在 `module/netatop.c:997` 报 `implicit declaration of function 'strncpy'`（`ERROR: package/feeds/packages/netatop failed to build.`）；Linux 7.3 已移除内核 `strncpy`。V5.13 在 `Apply Linux 7.3 package compatibility overlays` 中向 `netatop/patches/` 注入 `patches/netatop/001-kernel-7.3-strscpy.patch`：增加 `#include <linux/string.h>`，把 `strncpy(tip->command, current->comm, COMLEN)` 改为 `strscpy_pad(...)`（`tip` 已通过 `memset` 清零，零填充语义不变）。源码来自 SHA256 校验通过的 `netatop-3.1.tar.gz`，全包静态扫描确认仅此一处 `strncpy`，全量 kmod 与无线白名单保持不变。
  - **V5.12 libpfring 9.4.0 补丁整体替换**：`run 52435685131` 第 2 阶段在 `jool-4.1.15` 成功之后进入 `feeds/packages/libs/libpfring`，应用残留的旧版 `patches/0001-fix-cross-compiling.patch` 时 `userland/configure` 第 3873、3891 行 Hunk #1/#2 FAILED，导致 `ERROR: package/feeds/packages/libs/libpfring failed to build.`。V5.12 在 `Apply Linux 7.3 package compatibility overlays` 中整体替换 `libpfring` 的 `Makefile` 与 `patches/`：删除旧 `8.6.1` 的 `0001-fix-cross-compiling.patch`，复制上游 master 9.4.0 配套的 `001-fix-cross-compiling.patch` 与 `100-fix-compilation-warning.patch`（`patches/libpfring/patches/`）；同时复核 `speedtest-web` 上游包目录无 patches，覆盖 Makefile 无补丁残留风险。全量 kmod 与无线白名单保持不变。
  - **V5.11 jool 内核 7.3 兼容修正（修正 V5.10 补丁上下文）**：`run 52293266732` 的 `shared-plugins` 在 `feeds/packages/net/jool` 编译 `jool-4.1.15` 时，`jool_common.ko` 在 modpost 阶段报 `symbol 'snmp_fold_field' undefined!`；Linux 7.3 已移除 `snmp_fold_field` / `snmp_fold_field64` 的导出（`net/ipv4/af_inet.c` 不再 `EXPORT_SYMBOL_GPL`）。V5.10 在 `Apply Linux 7.3 package compatibility overlays` 中注入 `patches/jool/110-kernel-7.3-percpu-stats.patch`，但补丁按 `01ffe8a` 的 `snmp_get_cpu_field()` 上下文生成，与冻结提交 `b2ef294` 的 `snmp_fold_field(stats->mib, i)` 不匹配，导致 `run 52337716365` 第 2 阶段 Hunk #1 FAILED。V5.11 按 `b2ef294` 源码重新生成补丁，将 `jstat_query()` 的 `snmp_fold_field(stats->mib, i)` 改为 `per_cpu_ptr(stats->mib, cpu)->mibs[i]` 遍历累加，已在冻结源码上验证可干净应用，保留 `CONFIG_ALL_KMODS=y` 与无线白名单不变。
  - **V5.9 非 Wi-Fi 包 Linux 7.3 兼容覆盖**：`fibocom-qmi-wwan` 1.0.5 在 `qmi_wwan_f.c:1211` 报 `implicit declaration of function 'hrtimer_init'`，注入 `patches/fibocom-qmi-wwan/012-kernel-7.x-hrtimer-setup.patch` 后改用 `hrtimer_setup(&priv->agg_hrtimer, rmnet_usb_tx_agg_timer_cb, CLOCK_MONOTONIC, HRTIMER_MODE_REL)`；`libpfring` 8.6.1 在并行 `package/compile` 阶段失败，覆盖为上游 master 的 `9.4.0` 包定义（`PKG_HASH` 已按 codeload tarball 核对）；`speedtest-web` 在下载阶段失败，覆盖 `Makefile` 为同一固定提交 `d8ccc31d3ae0ed2833691e3b8fc6fd1795d1ec13` 的 codeload tar + SHA256。三项覆盖均在 feeds 安装后、`make download` 前执行，不涉及无线驱动和 `CONFIG_ALL_KMODS=y`。
  - **V5.8 macremapper 内核 7.3 兼容修正**：`run 52127526293` 第 2 阶段失败于 `feeds/packages/kernel/macremapper` 的 `mrm_rcdb.c:178`（`implicit declaration of function 'strncpy'`）；同文件 `mrm_runconf.c:279` 还有一处同类调用。V5.8 在 `build.yml` 新增 `Patch macremapper for Linux 7.3` 步骤，把 `patches/macremapper/03-kernel-7.x-strscpy.patch` 注入 feed 包补丁目录，将两处 `strncpy` 改为内核安全接口 `strscpy` / `strscpy_pad`（并在 `mrm_runconf.c` 显式包含 `<linux/string.h>`），保留全量 kmod 不屏蔽该包。
  - **V5.7 G7715V5 依赖链确认保留**：复核 `51962843166`、`52000649861`、`52024927854`、`52057720445`、`52077767083` 五次实际编译日志，失败原因分别为 `ath9k/gpio.c`、`carl9170/debug.c`、`b43/bus.c`，均与 G7715V5 依赖无关；最近一次 `52077767083` 在 `b43` 失败前已完成 `ath12k.o` 与 `ath.o` 链接。`kmod-ath`、`kmod-qcom-qmi-helpers`、`kmod-ath12k` 继续全部保留在白名单中，不剔除；`kmod-ath12k` 的传递依赖 `kmod-qrtr-mhi`、`kmod-qrtr`、`kmod-mhi-bus`、`kmod-mhi-pci-generic` 位于 `Network Support` / `Other modules` 子菜单，不在 `Wireless Drivers` 动态屏蔽范围内。
  - **V5.6 全量 kmod 无线驱动统一屏蔽**：`my_shared.config` 中保留历史已知问题包的显式 not set（ath9k 系列、carl9170、b43），但 `make defconfig` 会按 `CONFIG_ALL_KMODS=y` 默认值重新选中全部 kmod；实际由 `build.yml` 在 `make defconfig` 后解析 `tmp/.config-package.in` 的 `Wireless Drivers` 子菜单，枚举全部无线驱动 kmod，将白名单外全部包用 `sed` 写成 `# ... is not set`，并校验黑名单未选中、白名单仍选中。白名单：`kmod-cfg80211`、`kmod-mac80211`、`kmod-mt76-core`、`kmod-mt76-connac`、`kmod-mt7915e`、`kmod-mt7915-firmware`、`kmod-mt7916-firmware`；另因实机 G7715V5（QCN9224）profile 显式依赖，额外保留 `kmod-ath`、`kmod-qcom-qmi-helpers`、`kmod-ath12k`。其中 ath9k 的 `gpio.c`、carl9170 的 `debug.c`、b43 的 `bus.c` 已确认与内核 7.3.10 不兼容；屏蔽其它无关 Wi-Fi 驱动可避免同类失败；
  - 主题与仪表盘依赖的第三方源只在 `build.yml` 第 2 阶段准备（第 3 阶段只做 ImageBuilder 镜像组装，不克隆/不跑 feeds），因此单独把配置文件拿到原生 OpenWrt 编译会缺少对应包。
- **调整分组 / 增删插件**：修改对应分组配置的 `CONFIG_TARGET_DEVICE_...` 与包选择；改动后确保同一机型只出现在一份分组配置中，并把新增插件同步到 `configs/my_shared.config`（保证第 2 阶段也会编译它），同时检查 `build.yml` 中矩阵的 `extra_critical_pkgs` 是否仍匹配（例如从 `wifi-fttr` 组移除 FTTR 插件后，应同步去掉 `luci-app-zte-fttr` 的强制校验）。

### 8.1 插件清单调整记录（2026-12-26）

- **星标增量**：按 `包源全量包清单.csv` 中「是否加入固件包」列带 `*` 的条目（LuCI 插件 111 项 + 主题 24 项 = 135 项），与原有配置逐项去重后新增 **93 项**（插件 76 + 主题 17）到四份配置；原有配置条目未改动。`my_nowifi.config` 继续遵循“无 WiFi 不装 WiFi 专用插件”，不写入 7 个 WiFi 专用星标项（其中 5 个原本就被该组排除，本次新增 `luci-app-dcwapd`、`luci-app-autorepeater` 2 项同样不写入）。
- **主题**：四份配置均保留 25 个主题包（原有 `luci-theme-aerowrt` + 24 个星标主题）；LuCI 同时只能启用一个默认主题，星标主题全部安装但默认主题由安装顺序/`uci-defaults` 决定，如需固定默认主题应在上游或 `uci-defaults` 中明确指定。
- **10 项冲突取舍（四份配置同步，`build.yml` 关键包校验不变）**：

| 项 | 处理结果 |
|---:|---|
| 1 | 网易云解锁保留 `luci-app-unblockmusic` + `UnblockNeteaseMusic-Go`，删除 `luci-app-unblockneteasemusic`；`luci-app-mwan3helper` 保留；DNS 保持 `dnsmasq-full`，`my_shared.config` 额外开启 `dnsmasq_full_ipset`（仅第 2 阶段编译用） |
| 2 | PPPoE 保留原有 RP 版 `luci-app-rp-pppoe-server`（含 `rp-pppoe-common` / `rp-pppoe-server`）；移除 `luci-app-pppoe-server`（`02_luci` 20200326 旧版与 `08_small` 20260426 新版均不再参与编译） |
| 3 | 多拨删除 `luci-app-syncdial`，保留 `luci-app-multiaccountdial` |
| 4 | 删除 `luci-app-dae`、`luci-app-daed`、`luci-app-daede`、`luci-app-daed-next`；原有 `luci-app-v2raya`、`luci-app-pbr`、`luci-app-flowproxy`、`luci-app-prism` 保留 |
| 5 | `luci-app-dawn`、`luci-app-dcwapd`、`luci-app-autorepeater` 三个包全部保留；运行期不建议同时启用 `dawn` 与 `dcwapd`（都做无线协同/漫游），`autorepeater` 会切换中继模式 |
| 6 | Docker 删除 `luci-app-dockerman`，保留 `luci-app-docker` |
| 7 | 删除 `luci-app-istorex`、`luci-app-istorerouter`、`luci-app-istorego`；保留 `luci-app-store` 并显式保留 `luci-app-quickstart`（否则删掉 iStore 前端后会被依赖自动移除） |
| 8 | 文件管理保留 `luci-app-filebrowser`，删除 `luci-app-filebrowser-go`、`luci-app-filemanager`、`luci-app-fileassistant`、`luci-app-filetransfer` |
| 9 | 应用过滤保留 `luci-app-oaf`，删除 `luci-app-appfilter`（`appfilter` / `kmod-oaf` 后端仍由 `luci-app-oaf` 拉入） |
| 10 | 内网穿透保留 `luci-app-npc` 与 `npc`，删除 `luci-app-nps` 及 `luci-i18n-nps-zh-cn` |

- **调整后包行数（`CONFIG_PACKAGE_*=y`，2027-01-01 外部 feeds 选包写入后）**：`my_shared.config` 359 行（其中 `dnsmasq_full_ipset`、`luci-app-unblockmusic_INCLUDE_UnblockNeteaseMusic_Go` 为编译选项，实际包 357 个）、`my_wifi_fttr.config` 357 行、`my_wifi_only.config` 355 行、`my_nowifi.config` 339 行；四份配置均无重复 `CONFIG_PACKAGE_*` 行，且均不含 `luci-app-pppoe-server`。

### 8.2 外部 feeds 选包写入记录（2027-01-01）

- **选包来源**：`immortalwrt/packages@3f37537ae8f410bd300852330a0e540d71c70a95` 的 `net`、`kernel`、`ipv6`、`utils` 四个分类；`libs` 分类按空选处理（共享库由依赖闭包自动带入，不显式写入）。
- **最终显式选包（88 个实际包）**：`net` 50 目录 / 58 个实际包；`kernel + ipv6` 8 目录 / 8 个实际包（`kmod-usb-net-qmi-wwan-fibocom`、`kmod-macremapper`、`kmod-mdio-netlink`、`kmod-mtd-rw`、`kmod-ovpn-backports`、`kmod-usb-net-qmi-wwan-quectel`、`kmod-v4l2loopback`、`generate-ipv6-address`）；`utils` 19 目录 / 22 个实际包（`fft-eval`、`lm-sensors-detect`、`selinux-python` 已剔除）；`libs` 0 目录 / 0 个实际包。
- **写入方式**：88 个显式包中 10 个原已存在（`adguardhome`、`cloudflared`、`cpulimit`、`curl`、`ddns-go`、`mwan3`、`rtp2httpd`、`ttyd`、`wget-ssl`、`wifischedule`），其余 78 个按实际包名写入四份配置的 `# 3.2 外部 feeds 选包` 区块；`my_nowifi.config` 因无 WiFi 不写入 `wifischedule`（原已剔除）、`wavemon`、`kmod-macremapper`，实际新增 76 个。
- **5 组旧配置残留清理（四份配置同步执行）**：删除 `luci-app-smartdns`、`luci-app-v2raya`、`v2raya`、`xray-core`、`luci-app-udpxy`、`udpxy`、`luci-app-ddns`、`luci-app-dcwapd`，以及配套的 `luci-i18n-udpxy-zh-cn`、`luci-i18n-v2raya-zh-cn`；`my_nowifi.config` 原无 `luci-app-dcwapd`，实际删除 9 行。
- **fwupd 默认选项**：按用户确认保持上游默认，`FWUPD_LIBARCHIVE` 与 `FWUPD_PLUGIN_MODEMMANAGER` 均为默认 `y`，配置中不写 `is not set`；按共享配置默认选项的静态依赖闭包为 271 包。
- **编译前静态预检**：88 个显式包全部可解析、无缺依赖、无 `CONFLICTS` 命中；`rustdesk-server`、`dae`（含 `v2ray-geodata`）已整体剔除，不再需要 Rust/LLVM-BPF 工具链与内核 BTF 配置。首次全量编译重点观察 `kmod-mdio-netlink`、`kmod-mtd-rw` 及 `fwupd` 2.0.1/meson、`cpupower`、`quota`；运行期所需配置（OpenSSH 与 dropbear 22 端口二选一、AdGuardHome 与 dnsmasq 53 端口协调、mDNS 两个 init 服务启用等）在固件默认配置阶段落实。

---

## 9. 机型注册表（configs/devices.json）

门户数据源之一，`schema: 1`，共 **34 款** ZWRT 支持机型，数据整理自上游 [fxfall/ZWRT README](https://github.com/fxfall/ZWRT/blob/master/README.md)「支持机型与适配状态」及维护者个人实机档案。

```jsonc
{
  "schema": 1,
  "maintainer": "CarrolChen",
  "source": "https://github.com/fxfall/ZWRT (master 分支 README「支持机型与适配状态」)",
  "owned_title": "我的实机 · 已持有",
  "unowned_title": "未持有 · 未实机验证",
  "devices": [
    {
      "slug": "star_sg350h",              // OpenWrt profile 名（与固件附件中的 <slug> 对应）
      "name": "星网锐捷 STAR SG350H",     // 展示名
      "alias": "兼容 SG351 / SG350 v1.1", // 别名 / 兼容型号说明
      "soc": "zx279133",                  // SoC（zx279128 / zx279132 / zx279133）
      "cores": "双核",
      "hw": "512M / 256M NAND",           // 内存 / 闪存类型
      "category": "pon-nowifi",           // pon-nowifi / pon-wifi / router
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

**实机持有口径**：`owned: true` 表示维护者实际持有该机型（当前 7 款），门户会显示「★ 我的实机」与「✓ 已实机（持有）」徽章；其余 27 款标注「未持有 · 未实机验证」，**仅展示上游适配状态与刷机文档，本仓库不为其产出构建产物**。

---

## 10. 支持的 34 款机型与适配状态

> 说明：★ = 维护者持有实机（本仓库已编译，门户提供下载按钮）；其余机型仅收录上游适配状态与文档链接。文档路径相对 [fxfall/ZWRT@master](https://github.com/fxfall/ZWRT/tree/master)。

### 10.1 我的实机（7 款，已编译）

| 机型 | Profile (`slug`) | 编译分组 | SoC | 上游适配 | 实机备注 | 上游刷机文档 |
| --- | --- | --- | --- | --- | --- | --- |
| ★ 星网锐捷 STAR SG350H | `star_sg350h` | 无 WiFi + 无下联光口 | zx279133 | 🟢 已验证 | 已刷 ZWRT + zwrt-uboot，完成 SSH 只读备份与 WebUI 验收 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sg350h.md) |
| ★ 中兴 ZXHN F7005MV3 | `zte_f7005mv3` | 无 WiFi + 无下联光口 | zx279133 | 🟢 已验证 | 移动版，未拆封 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-f7005mv3.md) |
| ★ 中兴 ZXHN F7615TV3 | `zte_f7615tv3` | 只有 WiFi 无下联光口 | zx279133 | 🔵 测试中 | 电信版 1 台（原厂未拆封） | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| ★ 中兴 ZXHN G7615 | `zte_g7615` | 有 WiFi + 下联光口 | zx279132 | 🔵 测试中 | 电信 10 台 + 联通 3 台（ZX279132 四核，有 WiFi + 下联光口） | [TTL 与引导教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7615.md) |
| ★ 中兴 ZXHN G7615AV5 | `zte_g7615av5` | 有 WiFi + 下联光口 | zx279133 | 🟢 已验证 | 移动 FTTR 版 6 台 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7615av5.md) |
| ★ 中兴 ZXHN G7615V2 | `zte_g7615v2` | 有 WiFi + 下联光口 | zx279133 | 🔵 测试中 | 电信 9 台 + 联通 1 台 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7615v2.md) |
| ★ 中兴 ZXHN G7715V5 | `zte_g7715v5` | 有 WiFi + 下联光口 | zx279133 | 🟡 部分可用 | 移动 3 台 + 联通 1 台（Wi-Fi 7 QCN9224） | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7715v5.md) |

### 10.2 未持有 · 未实机验证（27 款）

| 机型 | Profile (`slug`) | SoC | 上游适配 | 上游刷机文档 |
| --- | --- | --- | --- | --- |
| 中移铁通 CMDC HX5-9saLite | `cmdc_hx5-9salite` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-hx5-9salite.md) |
| 中国移动 CMDC HX5-FM1Pro | `cmdc_hx5-fm1pro` | zx279132 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7615.md) |
| 创维 Skyworth SK-D840L | `skyworth_sk-d840l` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sk-d840l.md) |
| 创维 Skyworth SK-D840N | `skyworth_sk-d840n` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sk-d840n.md) |
| 创维 Skyworth SK-D847N | `skyworth_sk-d847n` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sk-d847n.md) |
| 星网锐捷 STAR SG651H | `star_sg651h` | zx279133 | 🟢 已验证 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN F7005TV3 | `zte_f7005tv3` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-f7005tv3.md) |
| 中兴 ZXHN F7615MV3 | `zte_f7615mv3` | zx279133 | 🟢 已验证 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-f7615mv3.md) |
| 中兴 ZXHN F7615MV30 | `zte_f7615mv30` | zx279133 | 🟢 已验证 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN G7615A | `zte_g7615a` | zx279132 | 🟢 已验证 | [Syzygy 刷机说明](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-g7615.md) |
| 中兴 ZXSLC SR1010 | `zte_zxslc-sr1010` | zx279133 | 🟢 已验证 | [双分区直刷教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sr1010.md) |
| 中兴 ZXSLC SR1010 Max | `zte_zxslc-sr1010-max` | zx279133 | 🟢 已验证 | [单槽扩容刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sr1010.md) |
| 中移铁通 CMDC DCMG150 | `cmdc_dcmg150` | zx279133 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-dcmg150.md) |
| 中兴 ZXHN F7015TV3 | `zte_f7015tv3` | zx279133 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN HX5-FM1Pro | `zte_hx5_fm1pro` | zx279132 | 🟡 部分可用 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN Z500（电信定制版） | `zte_zxhn-z500` | zx279128 | 🟡 部分可用 | [TTL/TFTP 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-zxhn-z500.md) |
| 中兴 问天 BE7200 MAX（ZXSLC SR7420） | `zte_zxslc-sr7420` | zx279133 | 🟡 部分可用 | [命令行首刷教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sr7420.md) |
| 创维 Skyworth SK-D841N | `skyworth_sk-d841n` | zx279133 | 🔵 测试中 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 创维 Skyworth SK-D849L | `skyworth_sk-d849l` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sk-d849l.md) |
| 创维 Skyworth SK-D849N CU | `skyworth_sk-d849n-cu` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-sk-d849n-cu.md) |
| 中兴 ZXHN F7015MV3 | `zte_f7015mv3` | zx279133 | 🔵 测试中 | [刷机方案总览](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN F7015UV3b | `zte_f7015uv3b` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-f7015uv3b.md) |
| 中兴 ZXHN F7615UV3b | `zte_f7615uv3b` | zx279133 | 🔵 测试中 | [TTL 刷机教程](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-f7615uv3b.md) |
| 中国移动 FXM6000（繁星 FTTR） | `cmcc_fxm6000` | zx279133 | 🧪 仅内存版 | [调试与刷机说明](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/ttl-flash-fxm6000.md) |
| 星网锐捷 STAR SG659HZ | `star_sg659hz` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXEN G100S/G100P-17N3 | `zte_g100s-17n3` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |
| 中兴 ZXHN G7611V2 | `zte_g7611v2` | zx279133 | 🧪 仅内存版 | [TFTP 内存启动说明](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md) |

**统计**：共 34 款（zx279133 × 29、zx279132 × 4、zx279128 × 1）；上游状态：已验证 15、部分可用 6、测试中 9、仅内存版 4；其中维护者实机 7 款（有 WiFi + 下联光口 4 款、只有 WiFi 无下联光口 1 款、无 WiFi + 无下联光口 2 款）、未持有 27 款。

---

## 11. 下载门户（GitHub Pages）

- **线上地址**：<https://carrolchen.github.io/AutoCompileFirmware_ZTE/>
- **技术形态**：纯 Python 标准库生成器 + 单文件静态 HTML（数据内嵌于 `window.INITIAL_DATA`，同时输出 `releases.json` 供前端刷新 / 二次消费），零前端构建链、零第三方依赖。
- **页面模块**：
  1. **构建状态卡**：最新 Release 的上游提交、实时比对的 `fxfall/ZWRT@master` 最新提交、本仓库最新 Release 摘要；
  2. **固件下载表**：34 款机型全表，支持标签筛选（全部 / ★ 我的实机 / 上游已验证 / 按 SoC）与关键词搜索；7 款实机带 `sysupgrade.bin` / `initramfs.itb` 下载按钮；
  3. **共享附件（校验 / 元数据 / 共用插件与内核模块）**：`sha256sums`、合并后的 `profiles.json`、按组的 `*.buildinfo`、按机型的 `rootfs.cpio.gz` / `.manifest`、第 2 阶段共用 `carrolchen-kmods-packages.tar.zst`（`kmods` 卡片）与 `carrolchen-plugins-packages.tar.zst`（`plugins` 卡片），附「复制链接」；
  4. **刷机与使用指南**：首次刷入（TTL / TFTP）、日常升级（LuCI / SSH）、文件说明与 Release 命名三个标签页；
  5. **Release 历史**：Tag、上游提交、Tag 日期、附件数、已构建机型、北京时间发布时间、`sha256sums` 链接；
  6. **全量文件浏览器**：最新 Release 全部附件按类别分组（含 `plugins` / `kmods` 归档）并支持筛选 / 复制链接；
  7. **浅色 / 深色主题**：右上角悬浮按钮一键切换，选择持久化到 `localStorage`（key：`zwrt-portal-theme`）。
- **数据来源**：
  - `configs/devices.json`（机型与实机标记）；
  - GitHub Releases API（发布记录与附件，需 Token，工作流用 `GITHUB_TOKEN`）；
  - GitHub Commits API（`fxfall/ZWRT@master` 最新提交，用于「上游有新提交」提示与页面上的「↻ 刷新检查」）。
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
| `--upstream-branch` | `master` | 上游分支名 |
| `--sibling-repo` | `CarrolChen/AutoCompileUboot_ZTE` | 姊妹仓库（页脚 / 导航链接） |
| `--site-url` | `https://carrolchen.github.io/AutoCompileFirmware_ZTE/` | 站点地址 |
| `--token` | 环境变量 `GITHUB_TOKEN` | GitHub Token |
| `--releases-json` | 无 | 离线模拟：读取本地 Releases API JSON |
| `--upstream-commit-json` | 无 | 离线模拟：读取本地 commit API JSON |
| `--skip-remote-upstream` | 否 | 跳过上游最新提交的实时查询 |
| `--max-releases` | `20` | Release 历史最多展示条数 |
| `--generated-at` | 当前时间 | 覆盖生成时间（ISO 8601，测试用） |

- **相关文档**：刷机前必读上游 [docs/flashing/README.md](https://github.com/fxfall/ZWRT/blob/master/docs/flashing/README.md)（分区方案、TTL 接线、备份清单、救砖路径）。

---

## 12. 二次开发与 Fork 指南

### 12.1 换掉实机清单 / 编自己的机型

1. 按机型硬件能力修改对应的分组配置：`configs/my_wifi_fttr.config`（有 WiFi + 下联光口）、`configs/my_wifi_only.config`（只有 WiFi 无下联光口）、`configs/my_nowifi.config`（无 WiFi + 无下联光口）中的 `CONFIG_TARGET_DEVICE_...`；同一机型只能出现在一份分组配置中。
2. 如果你新增 / 替换了插件，请同步更新 `configs/my_shared.config`，确保第 2 阶段 `shared-plugins` 也会编译它；否则第 3 阶段分组固件会无法使用共享插件集的完整性校验假设。
3. 若你去掉了某些主题 / 插件，请同步调整 `build.yml` 中第 2 阶段 `shared-plugins` 的关键包列表，以及第 3 阶段矩阵的 `extra_critical_pkgs`（`wifi-fttr` 额外校验 `luci-app-zmesh luci-app-zte-fttr`；`wifi-only` 额外校验 `luci-app-zmesh`；`nowifi` 为空），避免校验误报。
4. 在 Actions 手动运行 `Build ZWRT Firmware` 验证：先确认第 2 阶段 `shared-plugins` 成功产出 ImageBuilder 封装与两个 ipk 归档 tar.zst，再确认第 3 阶段三个矩阵 job 均成功，最后由 `publish` 自动合并发布。
5. 更新 `configs/devices.json`：修改对应机型的 `owned` 字段与 `owned_note`，必要时补充 / 调整机型条目（字段说明见 [第 9 节](#9-机型注册表configsdevicesjson)）；推送后 `pages.yml` 会自动重建门户。
6. 如果不需要门户或想换站点地址，可删除 `.github/workflows/pages.yml`，并把 `scripts/portal_assets/body.py` 中写死的按钮文案 / 指南内容改成自己的仓库信息；生成器默认值也可通过 `--builder-repo` 等参数覆盖。

### 12.2 自定义构建（说明由 build.yml 处理，不随配置文件自动生效）

- 新增第三方 feeds：在 `Add custom feeds / plugins` 步骤追加 `src-git <name> <repo>;<branch>`；注意**单包仓库**（根目录即包 Makefile）不能作为 feeds，应浅克隆到 `package/custom/<pkg>` 作为本地包。第 3 阶段不再拉 feeds，所有插件都必须由第 2 阶段 `shared-plugins` 编译进 ipk 归档，否则 ImageBuilder 会因缺包失败。
- 替换某个内置包：参考 `rtp2httpd` 的做法，在 `feeds update -a` 后原地覆盖包目录，避免同名包重复定义。
- 调整 ccache：仅第 2 阶段 `shared-plugins` 使用 ccache，`CCACHE_MAXSIZE` 默认 4 GB；`zwrt/dl` 与 `zwrt/.ccache` 拆分为两个独立缓存条目（v6），恢复使用稳定 key，构建结束后（含失败）显式保存。第 3 阶段只做 ImageBuilder 镜像组装，不使用 ccache。若超出 GitHub Actions 10 GB 缓存总额，可继续调小该值。
- 编译进度显示：第 2 阶段 4 条 make 由 `.github/scripts/build_progress.py` 顺序执行并包装，默认每 20 秒（`--interval`）输出一行 `[编译进度]` 日志进度条，包含总百分比、阶段 n/4、已用时间、预计剩余、已编译 X/Y 包与当前编译包。阶段进度按预期耗时加权（prepare 5% / target/compile 30% / package/compile 60% / target/install 5%），`package/compile` 阶段再结合 `.config` 启用包数与 `staging_dir/target-*/stamp/.*_installed`（及 `build_dir/target-*/*/.built`）产物数校正（包进度最多领先时间进度 25 个百分点）。GitHub Actions 没有原生百分比进度控件，进度以日志文本流呈现，刷新存在几十秒延迟，ETA 为按预期耗时的估算值。
- 新增会在三组间重名的共享附件时，记得在 `Collect artifacts` 给它加 `carrolchen-${CONFIG_ID}-` 前缀，否则 `publish` 会以「并发产物出现重名文件」失败；`profiles.json` / `sha256sums` 属于 `publish` 统一处理的范围，不要自行拷贝；`kmods` / `plugins` 归档只在第 2 阶段生成一次，不要再放进分组 `Collect artifacts`。

### 12.3 门户站点二次开发

- 样式与文案拆分为 `scripts/portal_assets/{template,css,body,js}.py`，改完推送即触发 Pages 重建（`pages.yml` 的 `push.paths` 已包含 `scripts/portal_assets/**`）。
- 新增 / 改名附件类型时，改 `scripts/build_pages_site.py` 顶部的 `ASSET_RE`、`classify_shared()`、`SHARED_KINDS` 以及 `scripts/portal_assets/js.py` 中的 `SHARED_INFO` / `ASSET_GROUPS`，不要散落在 HTML 里写死。

---

## 13. 故障排查与已知约束

| 现象 | 原因与处理 |
| --- | --- |
| 第 2 阶段 `mac80211` 报 `ath9k/gpio.c:95: error: assignment ... [-Wincompatible-pointer-types]` | 原因：`CONFIG_ALL_KMODS=y` 拉入 Atheros ath9k 驱动，其 `gc->set` 回调返回类型（void）与当前内核 7.3.10 的 `gpio_chip` 定义（int）不兼容。处理：V5.6 动态屏蔽 `Wireless Drivers` 子菜单会自动将 `kmod-ath9k` / `kmod-ath9k-common` / `kmod-ath9k-htc` 写为 `not set`；若仍报错，检查 `Apply shared .config` 是否成功解析 `tmp/.config-package.in` 以及黑名单断言是否被绕过 |
| 第 2 阶段 `mac80211` 报 `carl9170/debug.c: error: implicit declaration of function 'debugfs_real_fops'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 Atheros carl9170 驱动，其 `debug.c` 使用内核 7.3.10 已移除的 `debugfs_real_fops`，并引发后续 `container_of` static assertion 错误。处理：V5.6 动态屏蔽会自动将 `kmod-carl9170` 写为 `not set`；若仍报错，检查 `Apply shared .config` 的黑名单断言 |
| 第 2 阶段 `mac80211` 报 `b43/bus.c: error: implicit declaration of function 'bcma_block_read'`（以及 `bcma_block_write` / `ssb_block_read` / `ssb_block_write`） | 原因：`CONFIG_ALL_KMODS=y` 拉入 Broadcom b43 驱动，其 `bus.c` 调用内核 7.3.10 中已不存在的 `bcma_block_read/write`、`ssb_block_read/write`。处理：V5.6 动态屏蔽会自动将 `kmod-b43` 写为 `not set`；若仍报错，检查 `Apply shared .config` 的黑名单断言 |
| 第 2 阶段 `fibocom-qmi-wwan` 报 `qmi_wwan_f.c:1211: error: implicit declaration of function 'hrtimer_init'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 `fibocom-qmi-wwan-1.0.5`，其 `qmi_wwan_f.c` 使用 Linux 6.15 起已移除的 `hrtimer_init`。处理：V5.9 的 `Apply Linux 7.3 package compatibility overlays` 步骤会注入 `patches/fibocom-qmi-wwan/012-kernel-7.x-hrtimer-setup.patch`，改为 `hrtimer_setup`；若仍报错，检查补丁是否已复制到 `feeds/packages/kernel/fibocom-qmi-wwan/patches/` |
| 第 2 阶段 `jool` 报 `modpost: jool_common.ko: symbol 'snmp_fold_field' undefined!` | 原因：`CONFIG_ALL_KMODS=y` 拉入 `jool-4.1.15`，`jool_common.ko` 引用了 Linux 7.3 已不再导出的 `snmp_fold_field`（`net/ipv4/af_inet.c` 移除 `EXPORT_SYMBOL_GPL`）。处理：V5.11 的 `Apply Linux 7.3 package compatibility overlays` 会把 `patches/jool/110-kernel-7.3-percpu-stats.patch` 复制到 `feeds/packages/net/jool/patches/`，补丁按冻结提交 `b2ef294` 生成，将 `stats.c` 的 `jstat_query()` 由 `snmp_fold_field(stats->mib, i)` 改为遍历 `per_cpu_ptr(stats->mib, cpu)->mibs[i]` 累加；若仍报 Hunk FAILED，先核对 `feeds/packages/net/jool/Makefile` 的 `PKG_SOURCE_VERSION` 是否仍为 `b2ef294` 并检查补丁是否注入成功 |
| 第 2 阶段并行 `package/compile` 报 `libpfring failed to build` | 原因：feed 内 `libpfring 8.6.1` 在并行 `package/compile` 阶段失败；V5.9 覆盖为 `9.4.0` 后曾残留旧版 `0001-fix-cross-compiling.patch`，导致 `run 52435685131` 在 `userland/configure` 处 Hunk #1/#2 FAILED。处理：V5.9 起用 `patches/libpfring/Makefile` 覆盖为上游 `immortalwrt/packages` master 的 `9.4.0` 包定义；V5.12 起同步清空并安装 `patches/libpfring/patches/` 下的上游配套补丁 `001-fix-cross-compiling.patch` 与 `100-fix-compilation-warning.patch`；若仍失败，检查覆盖步骤是否执行、`feeds/packages/libs/libpfring/Makefile` 的 `PKG_VERSION` 以及 `patches/` 是否只含这两个补丁 |
| 第 2 阶段 `dahdi-linux` 报 `oct612x/.../oct6100_adpcm_chan.c:34: fatal error: octdef.h: No such file or directory` | 原因：`dahdi-linux 3.4.0` 多个子驱动 Kbuild 使用 Linux 7.3 已不再读取的 `EXTRA_CFLAGS`，且 `dahdi_dummy.c` 仍使用已移除的 `hrtimer_init`，多处 `del_timer_sync`/`del_timer` 仍为旧名。处理：V0.0.0.1（Run 87）的 `patches/open-app-filter/overlay.mk` 会在 `make defconfig` 包元数据解析阶段把 `patches/dahdi-linux/209-kernel-7.3-kbuild-and-timers.patch` 安装到 `feeds/telephony/libs/dahdi-linux/patches/`，统一改为 `ccflags-y`、`hrtimer_setup`、`timer_delete_sync`/`timer_delete`；若仍报错，检查补丁是否已注入及 `oct612x/Kbuild` 是否为 `ccflags-y` |
| `Download sources` 或第 2 阶段 `speedtest-web failed to build` | 原因：下载阶段原 `PKG_SOURCE_PROTO:=git` 源不可用；第 2 阶段编译阶段 Run 83 为 UPX host 路径问题，Run 84 进一步确认是 `Build/Compile` 内 `ifeq/endif` 被当作 shell 语句导致语法错误（已移除条件与 UPX 步骤）。处理：V5.9 用 `patches/speedtest-web/Makefile` 固定同一提交的 codeload tar + SHA256 源；Run 84 起 `Build/Compile` 仅调用 `$(call GoPackage/Build/Compile)`，并开启 `BUILD_LOG=1` 在失败步骤打印 `zwrt/logs/package/**`；断点状态见 `zwrt-build-state-<上游短SHA>` artifact |
| `Download sources` 或第 2 阶段报 `speedtestcli failed to build` | 原因：`luci-app-systools` 依赖选中 `feeds/small/speedtestcli`，原 `http://fw.koolcenter.com/binary/SpeedTestCli/speedtestcli-binary-1.2.0.tar.gz` 已返回 404。处理：V5.14 的 `Apply Linux 7.3 package compatibility overlays` 会用 `patches/speedtestcli/Makefile` 覆盖为 Ookla 官方 `ookla-speedtest-1.2.0-linux-aarch64.tgz`（SHA256 校验）并自定义 `Build/Prepare` 解包；若仍失败，检查覆盖步骤、`PKG_HASH` 与官方源可达性 |
| 第 2 阶段 `oaf` 报 `fwx_main.c:295: error: implicit declaration of function 'strncpy'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 small feed 内核模块 `oaf`，其 `fwx_main.c` / `fwx_client_fs.c` / `fwx_utils.c` 共 30 处调用 Linux 7.3 已移除的内核 `strncpy`。处理：V5.14 的 `Apply Linux 7.3 package compatibility overlays` 会向 `feeds/small/oaf/patches/` 注入 `patches/oaf/001-kernel-7.3-strncpy-compat.patch`，新增 `oaf_compat.h` 的 `oaf_compat_strncpy()` 替换全部调用并保留零填充与切片拷贝语义；若仍报错，检查补丁是否注入成功 |
| 第 2 阶段 `open-app-filter` 报 `app_filter.c:123: error: implicit declaration of function 'strncpy'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 immortalwrt/packages 冻结包 `open-app-filter`，其内核模块 `oaf/src` 的 `app_filter.c` / `af_utils.c` / `af_client_fs.c` 共 28 处调用 Linux 7.3 已移除的 `strncpy`。处理：V5.17 新增 `patches/open-app-filter/overlay.mk` 并由 `patches/speedtestcli/Makefile` 在 `make defconfig` 包元数据解析阶段 `include`，自动把 `patches/open-app-filter/001-kernel-7.3-strncpy-compat.patch` 安装到 `feeds/packages/net/open-app-filter/patches/`；补丁新增 `oaf_compat.h` 的 `oaf_compat_strncpy()` 替换全部 28 处调用并保留零填充与切片拷贝语义；若仍报错，检查补丁是否注入成功及 `oaf/src` 是否仍有 `strncpy` 调用 |
| 第 2 阶段 `ovpn-dco` 报 `main.c:371: error: 'OVPN_MODULE_VERSION' undeclared` | 原因：`ovpn-backports` 源码的 `main.c` 末尾引用 `OVPN_MODULE_VERSION`，该宏本应由根 Makefile 读取 `.version` 后通过 `ccflags-y` 注入；OpenWrt 包用 `KERNEL_MAKE + M=` 直接编译 `drivers/net/ovpn`，不执行根 Makefile，导致宏未定义。处理：V5.19 的 `patches/open-app-filter/overlay.mk` 会把 `patches/ovpn-dco/002-module-version-fallback.patch` 安装到 `feeds/packages/kernel/ovpn-dco/patches/`，为 `OVPN_MODULE_VERSION` 提供 `#ifndef` 缺省字符串回退；若仍报错，检查补丁是否注入成功及 `main.c` 尾部是否包含该回退块 |
| 第 2 阶段 `open-app-filter` 报 `af_client.c:541: error: 'NF_IP_PRI_FIRST' undeclared` / `NF_IP_PRI_LAST undeclared` | 原因：`af_client.c` 只包含 `<linux/netfilter.h>` 与 IPv6 netfilter 头，Linux 7.3 不再间接带入 IPv4 `NF_IP_PRI_*` 枚举。处理：V5.18 的 `patches/open-app-filter/overlay.mk` 会把 `patches/open-app-filter/002-kernel-7.3-netfilter-priority.patch` 与 001 一起安装到 `feeds/packages/net/open-app-filter/patches/`，为 `af_client.c` 显式加入 `#include <linux/netfilter_ipv4.h>`；若仍报错，检查 001/002 补丁是否均已注入且 `af_client.c` 的 include 已更新 |
| 第 2 阶段 `oaf` 报 `fwx_client.c:820: error: 'NF_IP_PRI_FIRST' undeclared` / `NF_IP_PRI_LAST undeclared` | 原因：`fwx_client.c` 只包含 `<linux/netfilter.h>` 和 IPv6 netfilter 头，Linux 7.3 不再间接带入 IPv4 `NF_IP_PRI_*` 枚举。处理：V5.16 的 `patches/oaf/001-kernel-7.3-strncpy-compat.patch` 会为 `fwx_client.c` 显式加入 `#include <linux/netfilter_ipv4.h>`；若仍报错，确认补丁已注入且 `fwx_client.c` 的 include 已更新 |
| 第 2 阶段 `netatop` 报 `netatop.c:997: error: implicit declaration of function 'strncpy'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 `netatop-3.1`，其 `module/netatop.c` 使用 Linux 7.3 已移除的内核 `strncpy`。处理：V5.13 的 `Apply Linux 7.3 package compatibility overlays` 会注入 `patches/netatop/001-kernel-7.3-strscpy.patch`，补齐 `<linux/string.h>` 并把 `strncpy` 改为 `strscpy_pad`；若仍报错，检查 `feeds/packages/admin/netatop/patches/001-kernel-7.3-strscpy.patch` 是否注入成功 |
| 第 2 阶段 `macremapper` 报 `mrm_rcdb.c:178: error: implicit declaration of function 'strncpy'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 `macremapper-1.1.0`，其 `mrm_rcdb.c` 与 `mrm_runconf.c` 使用内核 7.3.10 已不再声明/提供的 `strncpy`。处理：V5.8 的 `Patch macremapper for Linux 7.3` 步骤会注入 `patches/macremapper/03-kernel-7.x-strscpy.patch`，把两处调用改为 `strscpy` / `strscpy_pad` 并补齐 `<linux/string.h>`；若仍报错，检查该步骤是否成功把补丁复制到 `feeds/packages/kernel/macremapper/patches/` 以及 `patches` 目录是否随 checkout 拉取 |
| 第 2 阶段 `xtables-addons` 报 `ACCOUNT/xt_ACCOUNT.c:40: fatal error: compat_xtables.h: No such file or directory` | 原因：`xtables-addons 3.27` 的 `extensions/ACCOUNT/Kbuild`、`extensions/pknock/Kbuild` 与 `extensions/LUA/Kbuild` 使用 Linux 7.3 已不再读取的 `EXTRA_CFLAGS`，子目录模块丢失 `-I${src}/..` 等头文件路径；同包内核源码还存在 `strncpy`/`del_timer`/`from_timer` 与旧版 `nf_conntrack_helper_register` API。处理：V0.0.0.1（Run 78）的 `patches/open-app-filter/overlay.mk` 会在 `make defconfig` 包元数据解析阶段把 `patches/xtables-addons/600-kernel-7.3-xtables-compat.patch` 安装到 `feeds/packages/net/xtables-addons/patches/`，统一改 `ccflags-y`、`strscpy`/`memcpy`、`timer_delete`、`timer_container_of`，并把 `rtsp` 迁移到 `nf_ct_helper_init()` + 双参数注册；若仍报错，检查补丁是否已注入（`600-kernel-7.3-xtables-compat.patch` 应在既有 500 补丁之后应用）及 `ACCOUNT`/`pknock`/`LUA` 的 Kbuild 是否已为 `ccflags-y` |
| 第 2 阶段 `v4l2loopback` 报 `v4l2loopback.c:2337:9: error: too few arguments to function 'v4l2_fh_add'` / `v4l2loopback.c:2386:9: error: too few arguments to function 'v4l2_fh_del'` | 原因：`CONFIG_ALL_KMODS=y` 拉入 `feeds/packages/kernel/v4l2loopback`（`v4l2loopback 0.15.1`），Linux 6.18+（本仓库 7.3.10）将 `v4l2_fh_add/del` 改为双参数 `(struct v4l2_fh *, struct file *)`，旧版单参数调用编译失败。处理：V0.0.0.1（Run 76）的 `patches/open-app-filter/overlay.mk` 会在 `make defconfig` 包元数据解析阶段向 `feeds/packages/kernel/v4l2loopback/patches/` 注入 `patches/v4l2loopback/001-kernel-6.18-v4l2-fh-api.patch`，按上游 0.15.2/0.15.3 回移 Linux 6.18+ 兼容修复（双参数调用 + `file_to_v4l2_fh()` 访问器）；若仍报错，检查补丁是否已注入、`v4l2loopback.c` 的 `LINUX_VERSION_CODE >= KERNEL_VERSION(6, 18, 0)` 分支以及包源码版本是否仍为 `v0.15.1` |
| 第 2 阶段 `batman-adv` 报 `bat_v.c:816: error: struct batadv_hard_iface has no member named bat_v` / `redefinition of batadv_v_mesh_init` | 原因：routing feed 的 `batman-adv 2025.4` 包 Makefile 仍用 Linux 7.3 Kbuild 已不再读取的 `EXTRA_CFLAGS` 传递 `PKG_EXTRA_CFLAGS`，导致 `CONFIG_BATMAN_ADV_BATMAN_V` 未定义而 `bat_v.h`/`types.h` 走旧分支。处理：V0.0.0.1（Run 79）的 `patches/open-app-filter/overlay.mk` 会用 `patches/batman-adv/Makefile` 覆盖 `feeds/routing/batman-adv/Makefile`，将 `EXTRA_CFLAGS` 改为 `KCFLAGS`；若仍报错，检查覆盖是否生效及 `feeds/routing/batman-adv/Makefile` 是否包含 `KCFLAGS="$(KCFLAGS) $(PKG_EXTRA_CFLAGS)"` |
| 第 2 阶段 `luci-app-shortcutmenu` 报 `ERROR: info field version has invalid value: package version is invalid` | 原因：small feed 包的 `PKG_VERSION:=v0.0.5` 前导 v 不符合 apk 版本规则。处理：V0.0.0.1（Run 80）的 overlay 会用 `patches/luci-app-shortcutmenu/Makefile` 覆盖，将 `PKG_VERSION` 改为 `0.0.5`；若仍报错，检查覆盖是否生效 |
| 第 3 阶段完全没有启动 | 第 2 阶段 `shared-plugins` 失败或被跳过；`build` 的 `needs: [prepare, shared-plugins]` 要求第 2 阶段成功。先查看第 2 阶段哪一步失败（feeds、`make defconfig` 校验、`make package/compile`、ipk 数量或归档大小校验） |
| 第 2 阶段 `prepare` / `target/compile` / `package/compile` 编译失败 | 与全量 `make` 相同，可能是第三方 feeds / 上游包依赖问题；先看失败日志（`prepare` 失败查工具链，`target/compile` 失败查内核，`package/compile` 失败查具体插件 / kmod）。`CONFIG_ALL_KMODS=y` 已在 `my_shared.config` 及工作流中强制写入；V5.6 起非白名单 Wi-Fi 驱动已在 `make defconfig` 后统一写为 `not set`，若仍出现无线驱动编译错误，先检查该驱动是否未被 `Wireless Drivers` 子菜单覆盖或白名单误放行，再检查其它非 Wi-Fi 的隐藏 kmod；第 2 阶段失败时第 3 阶段不会启动，不会产出半成品 |
| 第 3 阶段报「分组配置不应包含 CONFIG_ALL_KMODS=y」 | 分组固件配置被误写入 `CONFIG_ALL_KMODS=y`；`all_kmods` 只允许出现在 `configs/my_shared.config` 与第 2 阶段，请从分组配置删除该行 |
| 第 3 阶段 `Apply .config` 报关键包未进入 `.config` | 包名拼写与当前 ZWRT / feeds 不一致，或该包所在 feeds 未成功拉取；`wifi-fttr` 额外校验 `luci-app-zmesh` / `luci-app-zte-fttr`，`wifi-only` 额外校验 `luci-app-zmesh`；若已从配置剔除请同步修改矩阵 `extra_critical_pkgs`，并同步 `my_shared.config` |
| `firewall` 与 `firewall4` 同时被选中 | `include/package-dumpinfo.mk` 的 `Default-Variant` 补丁未生效，或 `uci-firewall` 默认提供者异常；补丁目标字符串变化时需同步更新 `Patch package metadata` 步骤 |
| `publish` 被跳过、没有新 Release | 需要第 2 阶段与第 3 阶段 3 组全部成功才会运行 `publish`；先到 Actions 里分别查看 `shared-plugins` 与三个 `build-*` job 的日志。`fail-fast: false` 保证某一组失败时另外两组仍会继续跑完 |
| `publish` 报「并发产物出现重名文件」 | 三组生成了未按类前缀区分的同名共享文件；在 `Collect artifacts` 为它加上 `carrolchen-${CONFIG_ID}-` 前缀，或加入 `publish` 的合并白名单。第 2 阶段的 `carrolchen-kmods/plugins-packages.tar.zst` 不属于分组产物，不应重名 |
| 第 2 阶段 kmod / 插件归档小于 1 MB 或 ipk 数量为 0 | 说明 `package/compile` 未真正产出对应目录。检查 `/zwrt/bin/targets/zte/zx279133/packages` 与 `zwrt/bin/packages/aarch64_cortex-a53`；确认 `make package/compile` 是否被构建系统当作目标执行，并直接查看失败步骤日志中的 `ERROR: package/... failed to build.` |
| 三组并发组装耗时 / 磁盘压力大 | 第 2 阶段本身是一次全量插件 + 全量 kmods + ImageBuilder 封装的完整编译，是主要耗时；第 3 阶段 3 组并发只做 ImageBuilder 镜像组装（不再编译软件包或内核）。若第 2 阶段偏慢，优先查看 `Cache diagnostics` 输出的 dl/ccache 命中状态与实际大小，再检查 ccache 命中率；若第 3 阶段偏慢，优先检查解包/平铺 ipk 与单机型 `make image` 日志 |
| 匿名调用 GitHub API 报 403 / 429 | 匿名 API 限流（60 次/小时）；本地运行生成器时设置环境变量 `GITHUB_TOKEN`，或使用 `--releases-json` / `--upstream-commit-json` 离线模拟 |
| 门户中旧 Release 附件还是 `zwrt-` 前缀或 `carrolchen-wifi-*` | 属预期：2026-12-26 之前旧 Release 未追溯改名；V3.0 旧 Release 使用 `carrolchen-wifi-*` / `carrolchen-nowifi-*`；V4.0 起使用 `carrolchen-wifi-fttr-*` / `carrolchen-wifi-only-*` / `carrolchen-nowifi-*`；V5.0 起每机型 rootfs 为 `carrolchen-<group>-<slug>-rootfs.cpio.gz`，组级元数据为 `carrolchen-<group>-{config,version,feeds}.buildinfo`，manifest 为 `carrolchen-zte-zx27913x-<slug>.manifest`，共用插件包为 `carrolchen-kmods-packages.tar.zst` 与 `carrolchen-plugins-packages.tar.zst`，门户分类器兼容新旧命名 |
| `sync.yml` 一直跳过不编译 | 正常行为：定时触发时，最近 Release 的 Tag 已包含上游最新短 SHA 时不会重复编译；上游有新提交后会在下个 4 小时窗口自动触发。修复推送后若需用同一上游提交重新编译，请手动/自动触发 `workflow_dispatch`（`force_build` 默认 `true`，跳过 Release tag 比对）或稍后确认输入为 `true`；随后按第 2 阶段插件 → 第 3 阶段三组并发组装 → 第 4 阶段合并发布执行 |
| Gitee 等镜像 / 离线环境下载卡住 | 可在下载链接前拼接代理前缀（如 `https://githubadd01.19950628.xyz/`）再试，仅建议个人网络环境使用 |

---

## 14. 安全须知

1. **TTL 只接 GND / TX / RX**（3.3V 电平），**严禁接 VCC 电源脚**。
2. 动手前务必**先完整备份原厂分区**（尤其每台机器唯一的校准分区，如 `wlan` / `parameter tags` / `usercfg`），**严禁擦写原厂校准分区**。
3. 初次从原厂系统迁移，应先通过 `initramfs.itb` 内存启动（不写闪存，断电即复原）验证，再执行 `sysupgrade`；首次写入建议加 `-n` 不保留原厂配置。
4. 刷机前请逐个确认机型对应的上游文档（分区布局、U-Boot 环境变量、是否需要 Syzygy U-Boot / zxboot-ubi 等差异巨大）。
5. 本仓库固件按 `my_wifi_fttr.config`（有 WiFi + 下联光口组）、`my_wifi_only.config`（只有 WiFi 无下联光口组）、`my_nowifi.config`（无 WiFi + 无下联光口组）分别组装，可能包含第三方 feeds / 主题 / 插件，来源均在 `build.yml` 中明示；请自行评估供应链与合规风险。

---

## 15. 致谢与声明

- **上游固件**：[fxfall/ZWRT](https://github.com/fxfall/ZWRT)（`master` 分支）与 [fxfall/zwrt-uboot](https://github.com/fxfall/zwrt-uboot)，以及其刷机文档作者与所有贡献者。
- **页面风格参考**：[Nattsu39/ZWRT-builder](https://github.com/Nattsu39/ZWRT-builder)、[Nattsu39/ZWRT-uboot-builder](https://github.com/Nattsu39/ZWRT-uboot-builder)。
- **第三方 feeds / 主题**：`anothaDev/luci-theme-vantage`、`huladabang/luci-theme-maofan`、`kenzok8/openwrt-packages`、`kenzok8/small-package`、`AndroidDeals/luci-theme-smartisan`、`cheneylaw/luci-theme-lusion`、`stackia/rtp2httpd`。
- **姊妹项目**：[CarrolChen/AutoCompileUboot_ZTE](https://github.com/CarrolChen/AutoCompileUboot_ZTE)（ZWRT U-Boot 云编译与引导中心）。
- **声明**：本仓库为个人自用配置与自动化脚本的公开留档，便于同平台设备玩家参考复用；未附正式开源许可证，转载请注明来源。固件与刷机操作存在变砖、失去质保、合规等风险，使用即视为自行承担全部后果。
