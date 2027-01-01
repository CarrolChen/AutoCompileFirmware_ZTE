# AutoCompileFirmware_ZTE

[![Build](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/build.yaml?branch=main&label=Build)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/build.yaml)
[![Pages](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/pages.yaml?branch=main&label=Pages)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/pages.yaml)

ZWRT（`fxfall/ZWRT@master`）光猫/路由器固件云编译仓库：GitHub Actions 自动跟踪上游源码，按「上游检测 → 共用基础编译 → 两批并行封装 → 统一发布 + 门户部署」四阶段产出全部 34 款机型固件，并自动更新 GitHub Pages 下载门户。

当前统一版本：`V0.0.0.1`。全部口径统一使用「封装」，项目仅涉及 ZX279133 / ZX279132 / ZX279128，不写 `ZX279131`。

## 1. 四阶段架构

```mermaid
flowchart LR
  UP["fxfall/ZWRT@master"] -->|"Build 定时触发<br/>先调用 Sync 检查上游"| SYNC["Sync<br/>检查上游是否有新提交<br/>changed=true 才继续"]
  SYNC -->|"有更新 / 手动强制"| P0["Firmware · 第1阶段 prepare<br/>使用 Sync 输出的 SHA / Tag<br/>生成 owned / unowned 两批矩阵"]
  SYNC -.->|"无更新 changed=false<br/>跳过编译"| SKIP["不构建"]
  P0 --> P2["第2阶段 shared-plugins（3 个 target 底座并行）<br/>zte/zx279133 · zte/zx279132 · zx279128/generic<br/>统一 configs/my_shared.config<br/>最大线程 -j$(nproc) + 实时进度<br/>ccache/dl 缓存 + 断点续编 artifact"]
  P2 --> B1["第3阶段 build-owned（7 款并行封装）<br/>owned == true：已持有实机优先<br/>ImageBuilder 只组装，不重复编包"]
  B1 --> B2["第3阶段 build-unowned（27 款并行封装）<br/>owned == false：未持有、未实机验证<br/>首批全部成功后启动"]
  B2 --> PUB["第4阶段 publish<br/>合并 34 款产物 + profiles.json + sha256sums<br/>发布同一个 Release"]
  PUB --> PORTAL["Firmware 第4阶段后置 · deploy-portal<br/>调用 Pages（pages.yaml）<br/>自动更新下载门户"]
```

### 第 1 阶段：上游检测与准备
- `build.yaml`（显示名 `Build`）是整个构建体系的唯一总入口：按 `schedule`（每 4 小时检查上游）、`workflow_dispatch`（手动触发，默认 `force_build=true`）或 `repository_dispatch`（`upstream-updated`，上游主动推送/外部事件）启动。
- Build 的第 1 步调用 `sync.yaml`（显示名 `Sync`）检查上游 `fxfall/ZWRT@master` 最新提交与最新 Release；只有 `changed=true`（上游有更新、上游主动推送或手动强制）时，Build 才继续调用 `firmware.yaml`（显示名 `Firmware`）执行编译；`changed=false` 时直接跳过 Firmware，不编译。
- `prepare` job 读取上游 SHA、生成 `zwrt-<YYYYMMDD>-<短SHA>` Release tag，并从 `configs/device_models_config.json` 生成：
  - `owned_matrix`：`owned == true` 的 7 款已持有机型（第一批）；
  - `unowned_matrix`：`owned == false` 的 27 款未持有、未实机验证机型（第二批）。
- 每个矩阵条目携带 `index/total/percent`、`slug`、`target_id`、`wifi_flag`、`config_id=wifi|nowifi`。

### 第 2 阶段：共用基础编译（`shared-plugins`）
- OpenWrt 的内核、kmod 与 ImageBuilder 产物强绑定 target，因此保留 3 个 target 底座并行编译，但**统一使用同一份 `configs/my_shared.config`**（不再按 WiFi / 下联光拆分三份配置）：
  - `zte/zx279133`（29 款）
  - `zte/zx279132`（4 款：`zte_g7615`、`zte_g7615a`、`zte_hx5_fm1pro`、`cmdc_hx5-fm1pro`）
  - `zx279128/generic`（1 款：`zte_zxhn-z500`）
- 保留的现有优点：
  - 编译使用最大线程数 `-j$(nproc)`；
  - 实时进度百分比 / 进度条（`.github/scripts/build_progress.py`）；
  - ccache + dl 缓存加速（失败也保存，便于续跑命中）；
  - 断点续编：`zwrt-build-state-<target>-<上游短SHA>` artifact 保存 `build_dir/staging_dir/bin/logs`，下次同上游提交优先恢复。
- 保留 `CONFIG_ALL_KMODS=y`，仅屏蔽与 Linux 7.3 不兼容/非目标无线平台的驱动 kmod；无线白名单继续保留 `kmod-ath`、`kmod-qcom-qmi-helpers`、`kmod-ath12k`（G7715V5 QCN9224 依赖链）。
- `zx279128` 使用内嵌 initramfs 模式（不启用 `CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE`）；`zte` 两个 target 使用分离 initramfs 模式组装 `.itb`。

### 第 3 阶段：两批并行封装（`build-owned` → `build-unowned`）
- 只做 ImageBuilder 镜像组装，不再编译软件包；按 `config_id = wifi | nowifi` 过滤包集合：
  - `wifi=true`：纳入 WiFi 驱动、依赖与 LuCI；
  - `wifi=false`：剔除 WiFi 相关插件、中文语言包与通用 WiFi 包。
- 第一批 `build-owned`：7 款已持有实机**同时并行**封装（不是串行逐个等待）；
- 第二批 `build-unowned`：依赖 `build-owned` 全部成功，27 款未持有、未实机验证机型**同时并行**封装；
- 两批的 job 名称、日志与 Step Summary 均显示当前机型 `index/total` 与封装进度百分比 / 进度条。
- `scripts/build_initramfs_itb.sh` 已为全部 **34 款机型**建立内存引导映射（原只映射 7 款已持有，现已补齐剩余 27 款）：
  - 33 款 ZTE ZX279133 / ZX279132 机型：生成 FIT 格式 `initramfs.itb`（DTS、`DEVICE_DTS_CONFIG`、`FIT64` 与上游 `fxfall/ZWRT@master` 对齐；G7615/G7615A/HX5-FM1Pro/CMDC HX5-FM1Pro 使用 64 位 FIT 地址改写）；
  - 1 款 `zte_zxhn-z500`（ZX279128）：复用预编译 `zImage-initramfs` + DTB，按上游 `Build/uImage-ramboot-zx128` 规则生成 legacy `initramfs.uImage`（加载地址 `0x42800040`）。

### 第 4 阶段：统一发布 + 门户部署（`publish` → `deploy-portal`）
- `publish` 下载 `shared-zx279133/132/128` 与全部 `build-*` 单机型 artifact，合并：
  - 全部固件与 `.manifest` / `rootfs.cpio.gz` / `*.buildinfo` / `*-packages.txt`；
  - 三个 target 的 `profiles.json` 合并为一份；
  - 校验 34 款机型全部有产物后重算 `sha256sums`，用 `softprops/action-gh-release@v2` 发布 Release。
- `deploy-portal` job 在 `publish` 成功后通过 `uses: ./.github/workflows/pages.yaml` 调用 **Pages**，重建并部署 GitHub Pages 下载门户；最终发布链路为：Release 成功 → 门户构建 → Pages 部署，无遗漏。
- `pages.yaml` 同时保留 `push`（修改门户/配置路径）与 `workflow_dispatch` 手动触发；不再重复配置 `workflow_run`。

## 2. 工作流与目录

```text
.github/
├── workflows/
│   ├── build.yaml             # Build：总入口（schedule / workflow_dispatch / repository_dispatch）
│   ├── sync.yaml              # Sync：上游检测（由 Build 调用，输出 changed / sha / short / tag）
│   ├── firmware.yaml          # Firmware：四阶段编译 + 发布 + 调用 Pages 门户部署（仅 workflow_call）
│   └── pages.yaml             # Pages：支持 workflow_call / push / workflow_dispatch
├── actions/
│   ├── build-shared/          # 第 2 阶段 Composite Action（3 target 共用基础编译/缓存/断点续编）
│   └── assemble-device/       # 第 3 阶段单机型 ImageBuilder 封装（按 wifi 过滤、进度输出）
└── scripts/
    └── build_progress.py      # 编译/封装实时进度解析
configs/
├── my_shared.config           # 唯一共用插件/主题/包配置文件（统一 my_shared）
└── device_models_config.json  # 34 款机型唯一总配置（编译字段 + 门户展示元数据）
scripts/
├── build_initramfs_itb.sh     # 全部 34 款内存引导镜像映射与组装
├── build_pages_site.py        # 门户静态站点生成器（读取统一机型配置）
└── portal_assets/             # 门户 HTML/CSS/JS 资源生成脚本
patches/                       # 上游包 Linux 7.3 等兼容补丁
```

已废弃并从仓库删除：`configs/my_wifi_fttr.config`、`configs/my_wifi_only.config`、`configs/my_nowifi.config`、`configs/devices.json`（已合并进 `device_models_config.json`）、旧 `.github/workflows/build.yml`、`build_firmware.yaml`、`sync_source.yaml`、`pages.yml`。

## 3. 机型配置：`configs/device_models_config.json`

一份文件同时服务于编译矩阵、WiFi 过滤与门户展示，关键字段：

| 字段 | 说明 |
| --- | --- |
| `profile` | 编译 / ImageBuilder 使用的唯一 profile slug（与上游一致） |
| `vendor` / `model` | 厂商与型号 |
| `subtarget` | `zx279133` / `zx279132` / `zx279128` |
| `owned` | `true` 表示已持有实机（第一批优先并行封装）；`false` 表示未持有、未实机验证（第二批） |
| `wifi` | 是否具备 WiFi；封装阶段**只按此字段**决定是否编入 WiFi 驱动/依赖/LuCI |
| `downlink_optical` | 是否具备下联光口（FTTR 下行光） |
| `voice` | 是否具备语音（POTS/FXS/SLIC） |
| 其余元数据 | `name`、`alias`、`cores`、`hw`、`wifi_label`、`upstream_status`、`upstream_note`、`artifacts`、`doc_path`、`owned_note` 等门户展示字段 |

当前数量：总计 34 款，`owned=true` 7 款，`owned=false` 27 款。

## 4. 产物命名

- Release tag：`zwrt-<YYYYMMDD>-<上游短SHA>`（保持不变）；
- Release 名称：`ZWRT V0.0.0.1 · <tag>`；
- 正式升级包：`carrolchen-<target>-<slug>-squashfs-sysupgrade.bin`；
- 内存引导包：
  - ZTE 33 款：`carrolchen-zte-zx279133-<slug>-initramfs.itb` / `carrolchen-zte-zx279132-<slug>-initramfs.itb`；
  - ZX279128 Z500：`carrolchen-zx279128-zte_zxhn-z500-initramfs.uImage`；
- 单机型配置/包清单：`carrolchen-<wifi|nowifi>-<slug>-config.buildinfo`、`-packages.txt`、`.manifest`、`rootfs.cpio.gz`；
- 共用附件按 target 区分：`carrolchen-kmods-packages.tar.zst`（zx279133）、`...-zx279132.tar.zst`、`...-zx279128.tar.zst`（plugins、feeds/version.buildinfo 同理）；
- 合并元数据：`profiles.json`、`sha256sums`。

## 5. 下载门户（GitHub Pages）

门户地址：https://carrolchen.github.io/AutoCompileFirmware_ZTE/

- 生成器：`scripts/build_pages_site.py`，默认读取 `configs/device_models_config.json`，支持识别 `zwrt-` 与 `carrolchen-` 新旧前缀、`initramfs.itb` 与 `initramfs.uImage`，以及 `zte-zx279133` / `zte-zx279132` / `zx279128` 三个目标前缀；
- 自动更新：`Firmware` 的 `deploy-portal` job 在 Release 成功后调用 `pages.yaml`；手动或修改门户路径推送也触发；
- 手动触发：Actions → `Pages` → Run workflow。

## 6. 常见操作

### 手动触发编译
Actions → `Build` → Run workflow（`force_build=true`、`enable_ccache=true` 默认开启，手动触发会强制编译并自动完成 Build → Sync → Firmware 全链路）。

### 调整包集合
修改 `configs/my_shared.config` 中 `CONFIG_PACKAGE_*=y`；`wifi=false` 机型会自动剔除 WiFi 相关包。若调整无线驱动白名单，同步修改 `.github/actions/build-shared/action.yml` 中 `KEEP_WIFI_KMODS` 与 `.github/actions/assemble-device/action.yml` 中 `WIFI_ONLY_PACKAGES` / `WIFI_RE`。

### 调整机型
只修改 `configs/device_models_config.json`：
- 切换第一批/第二批：改 `owned`；
- 调整 WiFi 过滤依据：改 `wifi`；
- 新增机型：补 `profile`、`vendor`、`model`、`subtarget`、`owned`、`wifi`、`downlink_optical`、`voice` 以及门户展示字段；若为 ZTE 新机型，同时更新 `scripts/build_initramfs_itb.sh` 映射。

### 常见排查
| 现象 | 说明 |
| --- | --- |
| `Build` 中 `Sync` 判定不编译 | 上游无新提交或最近 Release tag 已包含该短 SHA，此时 `Sync.changed=false`，Firmware 会被跳过；需要强制重建时手动运行 `Build` 并设 `force_build=true` |
| 第 2 阶段 `zx279128` 配置检查 | `zx279128` 不启用分离 initramfs，只校验 `CONFIG_TARGET_ROOTFS_INITRAMFS=y`；`zte` 两个 target 才要求 `CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y` |
| 某机型未产出 | `publish` 在合并前会按 `device_models_config.json` 检查 34 款机型是否都有 `-<slug>-` 附件，缺失则明确报错 |
| 门户未更新 | 检查 `Firmware` 的 `deploy-portal` job 及 `Pages` 工作流；也可手动触发 `pages.yaml` |
| 断点续编未命中 | 断点状态 artifact 与上游短 SHA、target 绑定，保存 7 天；同提交重跑会自动尝试恢复，不存在则正常全量/缓存编译 |

## 7. 安全说明
本仓库固件基于上游 ZWRT/OpenWrt 与第三方 feeds，可能包含第三方插件、驱动与主题；来源在工作流与 `configs/my_shared.config` 中明示，请自行评估供应链与合规风险。刷机前请阅读上游刷机安全须知，TTL 只接 GND/TX/RX（3.3V 电平），严禁接 VCC，严禁擦写原厂校准分区。
