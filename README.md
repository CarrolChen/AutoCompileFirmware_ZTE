# AutoCompileFirmware_ZTE

[![Build](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/build.yaml?branch=main&label=Build)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/build.yaml)
[![Pages](https://img.shields.io/github/actions/workflow/status/CarrolChen/AutoCompileFirmware_ZTE/pages.yaml?branch=main&label=Pages)](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/actions/workflows/pages.yaml)

**ZWRT（`fxfall/ZWRT@master`）光猫 / 路由器固件云编译仓库**：由 GitHub Actions 自动检查上游更新，按「上游检测 → 共用基础编译 → 两批并行封装 → 统一发布 + 门户部署」四阶段产出 **34 款机型**固件，并自动更新 GitHub Pages 下载门户。

> 统一版本：`V0.0.0.1` ｜ 上游：`fxfall/ZWRT@master` ｜ 机型：34 款（已持有实机 7 + 未持有、未实机验证 27）
> 项目仅涉及 **ZX279133 / ZX279132 / ZX279128**；全流程统一使用术语「封装」。

## 1. 四阶段架构

```mermaid
flowchart LR
  UP["fxfall/ZWRT@master"] -->|"每 4 小时定时 / 手动 / 上游事件"| BUILD["01. Build · build.yaml<br/>唯一总入口 + guard 并发保护"]
  BUILD --> SYNC["02. Sync · sync.yaml<br/>比对上游提交与最新 Release<br/>输出 changed / sha / short / tag"]
  SYNC -.->|"changed=false：跳过"| SKIP["不编译"]
  SYNC -->|"changed=true 或 force_build=true"| P0["03. Firmware · 第1阶段 prepare<br/>锁定上游 SHA / Tag<br/>生成 owned 7 + unowned 27 两批矩阵"]
  P0 --> P2["第2阶段 shared-plugins（3 个 target 并行）<br/>zte/zx279133 · zte/zx279132 · zx279128/generic<br/>统一 configs/my_shared.config<br/>最大线程 + 实时进度 + ccache/dl 缓存 + 断点续编"]
  P2 --> B1["第3阶段 build-owned（7 款并行封装）<br/>owned=true：已持有实机优先"]
  B1 --> B2["第3阶段 build-unowned（27 款并行封装）<br/>owned=false：未持有、未实机验证"]
  B2 --> PUB["第4阶段 publish<br/>合并 34 款产物 + profiles.json + sha256sums<br/>发布同一个 Release"]
  PUB --> PORTAL["第4阶段 deploy-portal<br/>调用 04. Pages 更新下载门户"]
```

### 第 1 阶段：上游检测与准备

- `01. Build`（`build.yaml`）是唯一总入口，支持 `schedule`（每 4 小时）、`workflow_dispatch`（手动）与 `repository_dispatch`（`upstream-updated`）。
- 定时触发先由 `guard` 检查是否已有未完成的 Build 运行；有则本次定时触发失效，不排队、不打断正在进行的编译。
- `02. Sync`（`sync.yaml`）读取 `fxfall/ZWRT@master` 最新提交，与最新 Release tag 比对：`changed=true` 才继续调用 `03. Firmware`；`changed=false` 直接跳过。手动触发默认 `force_build=false`，需要强制重建时勾选 `force_build=true`。
- `prepare` 锁定上游 SHA / 短 SHA / Tag（`zwrt-<YYYYMMDD>-<短SHA>`），并从 `configs/device_models_config.json` 生成：
  - `owned_matrix`：`owned == true` 的 7 款已持有机型（第一批）；
  - `unowned_matrix`：`owned == false` 的 27 款未持有、未实机验证机型（第二批）。

### 第 2 阶段：共用基础编译（`shared-plugins`）

- 内核、kmod 与 ImageBuilder 产物强绑定 target，因此保留 3 个 target 底座并行编译，但**统一使用同一份 `configs/my_shared.config`**：
  - `zte/zx279133`：29 款；
  - `zte/zx279132`：4 款；
  - `zx279128/generic`：1 款。
- 速度与稳定性：
  - 编译使用最大线程 `-j$(nproc)`；
  - 实时进度百分比 / 进度条（`.github/scripts/build_progress.py`）；
  - ccache + dl 缓存加速，失败也会保存缓存；
  - 断点续编：`zwrt-build-state-<target>-<短SHA>` artifact 保存 `build_dir/staging_dir/bin/logs`，同提交重跑优先恢复。
- 保留 `CONFIG_ALL_KMODS=y`，仅屏蔽与 Linux 7.3 不兼容或非目标平台的驱动 kmod；`KEEP_WIFI_KMODS` 保留必需无线驱动模块（如 `kmod-ath`、`kmod-qcom-qmi-helpers` 等）及其依赖链。
- `zx279128` 使用内嵌 initramfs 模式（不启用 `CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE`）；`zte` 两个 target 使用分离 initramfs 模式组装 `.itb`。

### 第 3 阶段：两批并行封装（`build-owned` → `build-unowned`）

- 只做 ImageBuilder 镜像组装，不再编译软件包；按 `config_id = wifi | nowifi` 过滤包集合：
  - `wifi=true`：纳入 WiFi 驱动、依赖与 LuCI；
  - `wifi=false`：剔除 WiFi 驱动、依赖、LuCI 与相关通用包。
- 第一批 `build-owned`：7 款已持有实机**同时并行**封装；
- 第二批 `build-unowned`：依赖第一批全部成功，27 款未持有、未实机验证机型**同时并行**封装；
- 两批的 job 名称、日志与 Step Summary 均显示当前进度 `index/total` 与百分比。
- `scripts/build_initramfs_itb.sh` 为全部 34 款机型映射内存引导镜像：
  - 33 款 ZTE ZX279133 / ZX279132：生成 FIT 格式 `initramfs.itb`；
  - 1 款 `zte_zxhn-z500`（ZX279128）：生成 legacy `initramfs.uImage`（加载地址 `0x42800040`）。

### 第 4 阶段：统一发布 + 门户部署（`publish` → `deploy-portal`）

- `publish` 合并 `shared-zx279133/132/128` 与全部单机型 artifact：
  - 固件、`.manifest`、`rootfs.cpio.gz`、`*.buildinfo`、`*-packages.txt`；
  - 三个 target 的 `profiles.json` 合并为一份；
  - 校验 34 款机型全部有产物后重算 `sha256sums`，通过 `softprops/action-gh-release@v2` 发布 Release。
- `deploy-portal` 在 `publish` 成功后调用 `04. Pages`（`pages.yaml`），自动重建并部署下载门户；最终链路：**Release 成功 → 门户构建 → Pages 部署**。

## 2. 工作流与目录

```text
.github/
├── workflows/
│   ├── build.yaml             # 01. Build：总入口（schedule / workflow_dispatch / repository_dispatch）
│   ├── sync.yaml              # 02. Sync：上游检测（由 Build 调用）
│   ├── firmware.yaml          # 03. Firmware：四阶段编译、封装、发布并调用 Pages（仅 workflow_call）
│   └── pages.yaml             # 04. Pages：支持 workflow_call / push / workflow_dispatch
├── actions/
│   ├── build-shared/          # 第2阶段 Composite Action（3 target 共用基础编译/缓存/断点续编）
│   └── assemble-device/       # 第3阶段单机型 ImageBuilder 封装（按 wifi 过滤、进度输出）
└── scripts/
    └── build_progress.py      # 编译/封装实时进度解析
configs/
├── my_shared.config           # 唯一共用插件/主题/包配置文件
└── device_models_config.json  # 34 款机型唯一总配置（编译字段 + 门户展示元数据）
scripts/
├── build_initramfs_itb.sh     # 全部 34 款内存引导镜像映射与组装
├── build_pages_site.py        # 门户静态站点生成器
└── portal_assets/             # 门户 HTML/CSS/JS/模板资源
patches/                       # 上游包 Linux 7.3 等兼容补丁
```

已废弃并删除：`configs/my_wifi_fttr.config`、`configs/my_wifi_only.config`、`configs/my_nowifi.config`、`configs/devices.json`、旧 `.github/workflows/build.yml`、`build_firmware.yaml`、`sync_source.yaml`、`pages.yml`。

## 3. 机型配置：`configs/device_models_config.json`

一份文件同时服务于编译矩阵、WiFi 过滤与门户展示：

| 字段 | 说明 |
| --- | --- |
| `profile` | 编译 / ImageBuilder 使用的唯一 profile slug（与上游一致） |
| `vendor` / `model` | 厂商与型号 |
| `subtarget` | `zx279133` / `zx279132` / `zx279128` |
| `owned` | `true`：已持有实机（第一批优先并行封装）；`false`：未持有、未实机验证（第二批） |
| `wifi` | 是否具备 WiFi；封装阶段**只按此字段**决定是否编入 WiFi 驱动/依赖/LuCI |
| `downlink_optical` | 是否具备下联光口（FTTR 下行光） |
| `voice` | 是否具备语音（POTS/FXS/SLIC） |
| 其余元数据 | `name`、`alias`、`cores`、`hw`、`wifi_label`、`upstream_status`、`upstream_note`、`artifacts`、`doc_path`、`owned_note` 等门户展示字段 |

当前数量：总计 34 款，`owned=true` 7 款，`owned=false` 27 款。

## 4. 产物命名

- Release tag：`zwrt-<YYYYMMDD>-<上游短SHA>`；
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

- 内容：上方「已持有机型编译清单」7 款，下方「未持有机型编译清单」27 款；支持机型筛选、固件与共享附件下载、Release 历史、全量文件浏览器与深浅色主题；
- 页面：整页铺满、宽屏自适应、顶部彩色徽章链接、右下角回到顶部悬浮按钮、页脚居中显示；
- 生成器：`scripts/build_pages_site.py`，默认读取 `configs/device_models_config.json`，兼容 `carrolchen-` / `zwrt-` 新旧附件前缀；
- 自动更新：`Firmware` 的 `deploy-portal` job 在 Release 成功后调用 `pages.yaml`；修改门户路径 push 或 Actions → `04. Pages` 手动触发也可重建。

## 6. 常见操作

### 手动触发编译

Actions → `01. Build` → Run workflow：

- `force_build` 默认 `false`，仅按上游变更检测决定是否编译；
- 需要强制重建时勾选 `force_build=true`；
- `enable_ccache` 默认 `true`，启用 ccache + dl 缓存加速。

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
| `01. Build` 中 `02. Sync` 判定不编译 | 上游无新提交或最新 Release 已包含该短 SHA，此时 `changed=false`，Firmware 会被跳过；需要强制重建时手动运行 `01. Build` 并设 `force_build=true` |
| `01. Build` 定时触发被跳过 | `guard` 检测到已有未完成的 Build 运行，本次定时触发按并发保护失效 |
| 第 2 阶段 `zx279128` 配置检查 | `zx279128` 不启用分离 initramfs，只校验 `CONFIG_TARGET_ROOTFS_INITRAMFS=y`；`zte` 两个 target 才要求 `CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y` |
| 某机型未产出 | `publish` 合并前按 `device_models_config.json` 检查 34 款机型是否都有 `-<slug>-` 附件，缺失则明确报错 |
| 门户未更新 | 检查 `03. Firmware` 的 `deploy-portal` job 及 `04. Pages`；也可手动触发 `pages.yaml` |
| 断点续编未命中 | 断点状态 artifact 与上游短 SHA、target 绑定，保存 7 天；同提交重跑自动尝试恢复，不存在则正常全量/缓存编译 |
| 第 2 阶段日志出现 `staging_dir/host/bin/ninja: No such file or directory` | 属于 `tools/ninja` 探测 host ninja 时的 stderr 噪声；`build-shared` 在 `make defconfig` 前应用 `patches/tools/100-tools-ninja-suppress-probe-error.patch` 增加 `2>/dev/null`，保留 `--bootstrap` 并消除误导性报错 |
| 第 2 阶段 `kmod-crypto-chacha20poly1305` 缺 `libpoly1305.ko` | Linux 7.3 下 `crypto/chacha20poly1305.ko` 直接依赖 `libpoly1305.ko`；`build-shared` 在 `make defconfig` 前应用 `patches/kernel-linux/100-kernel-7.3-crypto-chacha20poly1305-libpoly1305-dep.patch`，为该包补充 `+kmod-crypto-lib-poly1305` 依赖 |
| 第 2 阶段 `kmod-fs-nfs-v3` 报 `fs/nfs/nfsv3.ko is missing` | Linux 7.3 下 `NFS_V3` 为 tristate 且依赖 `NFS_FS`，`target/linux/generic/config-7.3` 基线为 `# CONFIG_NFS_FS is not set` 与 `CONFIG_NFS_V3=y`，仅靠包级 `KCONFIG` 无法把已有的 `y` 降级为 `m`；`build-shared` 在 `make defconfig` 前应用 `patches/kernel-linux/101-kernel-7.3-fs-nfs-v3-enable-module.patch`，将 `generic/config-7.3` 改为 `CONFIG_NFS_FS=m` 与 `CONFIG_NFS_V3=m`，并在断点恢复后刷新该文件时间戳强制重新合并内核配置 |
| 第 2 阶段 `rtpengine` 报 `linux/netfilter/xt_RTPENGINE.h: No such file or directory` | Linux 7.3 Kbuild 不再读取 `EXTRA_CFLAGS`，`kernel-module/Makefile` 的 `-D__RE_EXTERNAL` 与 `RTPENGINE_VERSION` 未生效；`overlay.mk` 将 `patches/rtpengine/105-kernel-7.3-kbuild-ccflags.patch` 注入 rtpengine 补丁目录，把两处 `EXTRA_CFLAGS` 改为 `ccflags-y` |
| 第 2 阶段 `target/install` 报 `root.orig-zte: No such file or directory` 或 `root-zte/init` 无法创建 | `package/install` 负责把 rootfs 安装到 `root-zte` 并复制为 `root.orig-<board>`；`build_progress.py` 阶段序列原先缺少 `package/install`，导致 `target/install` 与 ImageBuilder 封装缺少根文件系统基线；现按 `prepare → target/compile → package/compile → package/install → target/install` 顺序执行 |
| 第 2 阶段断点恢复后 `kmod-fs-nfs-v3` 仍报 `nfsv3.ko is missing` | 恢复 `staging_dir/*/stamp/*` 后与刷新 `config-7.3` 可能同秒，`timestamp.pl` 判定 `target/compile` 仍为最新而跳过内核重编；同时断点状态中的旧 `build_dir/*/linux-*/linux-*/.config.prev` 若已包含 NFS 配置，`Kernel/Configure` 的 `cmp -s .config.set .config.prev` 会误判无需更新，导致实际 `.config` 仍缺 `CONFIG_NFS_FS=m`/`CONFIG_NFS_V3=m`；`build-shared` 现删除恢复状态中的 `.target_compile` stamp 与内核 `.config.prev`，并在刷新 `config-7.3` 时间戳前错开 1 秒，强制同步 `.config` 并编译模块 |
| 第 2 阶段 `package/install` 失败且 `logs/package/error.txt` 指向历史失败包 | 断点 artifact 同时恢复旧 `logs`、旧 `staging_dir/*/pkginfo/*.install` 与 rootfs 安装 stamp，旧包清单会要求安装本轮未编译的旧包 `.apk`；`build-shared` 恢复时清理 `zwrt/logs`、`staging_dir/*/pkginfo` 与 `root-*/stamp` 文件，并将 `private-key.pem`/`public-key.pem` 纳入断点 artifact 保持 APK 签名一致 |
| 第 2 阶段 `package/install` 报 `trying to overwrite etc/init.d/autoreboot` / `etc/config/design` / `etc/config/autoreboot` | 外部 feeds 的 `luci-app-autoshell` 重复携带 `init.d/autoreboot`，`luci-app-mac` 重复携带旧版 `etc/config/autoreboot`，`luci-app-design-config` 重复携带 `luci-theme-design` 已安装的 `etc/config/design`；`build-shared` 在 feeds 安装后执行 `patches/luci-package-conflicts/fix_conflicts.py`，仅移除重复文件并移除 `luci-app-mac` 旧版定时重启菜单入口，所有已选插件包继续编译与封装 |
| 第 2 阶段 `zx279128` 仍报 `kmod-fs-nfs-v3` 缺 `fs/nfs/nfsv3.3.ko`（或 `nfsv3.ko`） | `target/linux/zx279128/config-7.3` 中 `# CONFIG_NETWORK_FILESYSTEMS is not set` 覆盖了 generic 的 `CONFIG_NETWORK_FILESYSTEMS=y`，即使 `.config.set` 临时含 `CONFIG_NFS_FS=m`/`CONFIG_NFS_V3=m`，Kbuild `syncconfig` 也会因父菜单关闭而丢弃 NFS 配置；`build-shared` 在应用 generic NFS 补丁后同步把 zx279128 目标内核配置改为 `CONFIG_NETWORK_FILESYSTEMS=y` |
| 第 2 阶段 `zx279132/zx279133` 的 `target/install` 报 `kmod-zte-nnp-wed (no such package)` | 上游内置 `package/kernel/zte-nnp-wed`（`SUBMENU:=Wireless Drivers`）是 ZTE WED 自定义硬件卸载提供者，被 Wireless Drivers 屏蔽逻辑误屏蔽；`build-shared` 将 `kmod-zte-nnp-wed` 加入 `KEEP_WIFI_KMODS` 白名单继续编译封装 |
| 第 2 阶段 `target/install` 报 `firewall` 与 `firewall4` 同时安装/冲突 | `luci-app-firewall` 依赖虚拟包 `uci-firewall`，`firewall`（旧 fw3）与默认 `firewall4` 同时被选中；`build-shared` 在 `make defconfig` 后自动取消 `CONFIG_PACKAGE_firewall` 并显式保留 `CONFIG_PACKAGE_firewall4=y`，确保只安装 firewall4 与 fw4 规则 |
| 第 2 阶段编译错误只显示 `make <target>: build failed` 而无具体报错 | `OPENWRT_VERBOSE=s` 写入构建步骤环境，关闭上层 make 对子 make 的静默重定向并保留精简报错输出，真实编译错误可直接在 job 日志中查看 |

## 7. 安全说明

本仓库固件基于上游 ZWRT / OpenWrt 与第三方 feeds，可能包含第三方插件、驱动与主题；来源在工作流与 `configs/my_shared.config` 中明示，请自行评估供应链与合规风险。刷机前请阅读上游刷机安全须知：TTL 只接 GND/TX/RX（3.3V 电平），严禁接 VCC，严禁擦写原厂校准分区。
