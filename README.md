# ZWRT 固件云编译（CarrolChen 自用）

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT) `next` 分支的 GitHub Actions 云编译仓库，只为自己名下的 7 款中兴光猫实机产出固件，并同步发布到 [GitHub Releases](https://github.com/CarrolChen/AutoCompileFirmware_ZTE/releases) 与 [固件下载门户](https://carrolchen.github.io/AutoCompileFirmware_ZTE/)。

当前版本：**Beta V4.0**（三分组 + 严格三阶段流水线）。

---

## 一、机型分组（按硬件能力，3 份配置）

| 分组 ID | 分组 | 配置文件 | 机型（7 款） | 说明 |
|---|---|---|---|---|
| `wifi-fttr` | 有 WiFi + 有下联光口 | `configs/my_wifi_fttr.config` | `zte_g7615`（G7615 V1）、`zte_g7615av5`、`zte_g7615v2`、`zte_g7715v5` | 保留 `luci-app-zte-fttr` / `zte-fttrd` 与 WiFi 相关插件 |
| `wifi-only` | 只有 WiFi、无下联光口 | `configs/my_wifi_only.config` | `zte_f7615tv3` | 相对 `wifi-fttr` 仅去掉 `luci-app-zte-fttr` / `zte-fttrd`，保留 WiFi 插件与 `luci-app-zmesh` |
| `nowifi` | 无 WiFi + 无下联光口 | `configs/my_nowifi.config` | `star_sg350h`、`zte_f7005mv3` | 在上一组基础上去掉 WiFi / 无线中继 / FTTR 相关插件及对应中文语言包 |

补充配置文件：`configs/my_shared.config`（第 2 阶段共用插件编译专用，含 7 款 profile 与 `CONFIG_ALL_KMODS=y`，不用于发布固件镜像）。

> G7615 V1（`zte_g7615`）按实机确认具备 WiFi + 下联光口，已固定归入 `wifi-fttr` 组。

---

## 二、触发与三阶段编译流程

```mermaid
flowchart TD
    A[sync.yml 每 4h 检查 fxfall/ZWRT@next] -->|发现新提交| B[调用 build.yml 一次]
    B --> P[第1阶段 prepare：锁定 SHA / 短SHA / Release tag]
    P --> S[第2阶段 shared-plugins：my_shared.config + all_kmods=true<br/>先编译全部共用插件与全量 kmods 单独包]
    S -->|needs: shared-plugins 成功后同时启动| W1[第3阶段 wifi-fttr：4 款并发编译]
    S --> W2[第3阶段 wifi-only：1 款并发编译]
    S --> W3[第3阶段 nowifi：2 款并发编译]
    W1 --> PUB[第4阶段 publish：合并 3 组固件 + 第2阶段插件包，统一重算 sha256sums 并发布]
    W2 --> PUB
    W3 --> PUB
```

### 第 1 步：上游同步触发（`sync.yml` Beta V1.6）

- 每 4 小时（北京时间 00/04/08/12/16/20 点）检查一次 `fxfall/ZWRT@next` 最新 SHA；
- 与最新 Release tag（`zwrt-YYYYMMDD-短SHA`）比对，确认上游有代码推送后，**只调用一次** `build.yml`；
- 触发时不再传 `config_file` / `all_kmods`，三阶段和分组全部由 `build.yml` 内部固定执行。

### 第 2 步：共用插件先编译（`shared-plugins` job）

- 必须等 `prepare` 完成；
- 使用 `configs/my_shared.config`，并固定追加 `CONFIG_ALL_KMODS=y`；
- 按 `make prepare` → `make target/compile` → `make package/compile` 顺序编译工具链、内核、全部插件与全量 kmod 包（不生成三组固件镜像）；
- 产出并上传 artifact：`carrolchen-kmods-packages.tar.zst`（全量 kmod ipk）与 `carrolchen-plugins-packages.tar.zst`（全部通用插件 ipk）。

### 第 3 步：三组固件同时并发编译（`build` 矩阵 job）

- `needs: [prepare, shared-plugins]`：只有第 2 步全部成功后才启动；
- 矩阵 3 项通过 GitHub Actions 并发启动，分别执行 `wifi-fttr`、`wifi-only`、`nowifi` 三份配置，**不是串行**；
- 三组固件 job 均不启用 `CONFIG_ALL_KMODS`，也不再各自打包 kmods；
- `fail-fast: false`：任意一组失败不取消另外两组，但 `publish` 不会发布半成品。

### 第 4 步：合并发布（`publish` job）

- `needs: [prepare, shared-plugins, build]`；
- 下载第 2 阶段插件包 artifact 与三组固件 artifact；
- 合并三组 `profiles.json`（7 款机型）、统一重算 `sha256sums`；
- 校验 7 款机型的 `squashfs-sysupgrade.bin` / `initramfs.itb` 与两个插件归档齐全后，发布到同一个 Release（tag 保持 `zwrt-YYYYMMDD-短SHA`）。

### 关于 Runner 隔离与“共用插件”的说明

GitHub 托管 runner 之间不共享构建目录，因此第 2 阶段编出的 ipk 以 artifact 固化并随 Release 发布，**不会直接挂载进第 3 阶段 rootfs**；第 3 阶段通过 shared cache `restore-keys` 复用第 2 阶段的 `dl` 与 ccache 来减少重复下载与编译，并在各自固件编译时按分组配置构建所需包。这是托管 runner 上可落地的严格三阶段实现。

---

## 三、发布附件命名

| 附件 | 说明 |
|---|---|
| `carrolchen-zte-zx279132-zte_g7615-squashfs-sysupgrade.bin` / `-initramfs.itb` | G7615 V1 固件 |
| `carrolchen-zte-zx279133-<slug>-squashfs-sysupgrade.bin` / `-initramfs.itb` | 其余 6 款固件 |
| `carrolchen-<wifi-fttr\|wifi-only\|nowifi>-zte-zx279133-rootfs.cpio.gz` | 三组 rootfs 归档 |
| `carrolchen-<wifi-fttr\|wifi-only\|nowifi>-zte-zx279133.manifest` | 三组软件包清单 |
| `carrolchen-<wifi-fttr\|wifi-only\|nowifi>-config/feeds/version.buildinfo` | 三组构建信息 |
| `profiles.json` | 三组合并后的 7 款机型元数据 |
| `carrolchen-kmods-packages.tar.zst` | 第 2 阶段全量 kmod ipk 归档（三组共用） |
| `carrolchen-plugins-packages.tar.zst` | 第 2 阶段通用插件 ipk 归档（三组共用） |
| `sha256sums` | 统一重算的 SHA256 校验清单 |

2026-12-26 起发布附件前缀为 `carrolchen-`（固件内部版本标识仍为 ZWRT）；门户与解析器同时兼容旧的 `zwrt-` 前缀。

---

## 四、门户与脚本

- `scripts/build_pages_site.py`：读取 Release API 与 `configs/devices.json`，生成单文件门户；
- `scripts/portal_assets/{body,js,css,template}.py`：门户静态资源与前端逻辑；
- `.github/workflows/pages.yml`：构建工作流完成后或修改门户相关文件时自动重建并部署 GitHub Pages。

---

## 五、故障排查

- **第 2 阶段失败**：第 3 阶段不会启动，也不会发布；优先查看 `shared-plugins` 日志中的 `make prepare / target/compile / package/compile` 报错；
- **分组配置出现 `CONFIG_ALL_KMODS=y`**：工作流会直接报错退出，all_kmods 只允许出现在第 2 阶段；
- **关键包缺失**：工作流会在 `make defconfig` 后断言 `luci-app-package-manager / luci-app-rtp2httpd / luci-app-vantage-* / luci-app-maofan / luci-theme-smartisan / luci-theme-lusion` 等关键包；
- **重跑方式**：Actions → `Build ZWRT Firmware` → `Run workflow`；`sync.yml` 自动触发只在上游有新提交时发生。

---

## 六、刷机安全

TTL 只接 GND / TX / RX（3.3V），**严禁接 VCC 电源脚**；刷机前先备份原厂全部分区，**严禁擦写原厂校准分区**（wlan / parameter tags / usercfg 等）。详细刷机步骤见上游 [docs/flashing/README.md](https://github.com/fxfall/ZWRT/blob/next/docs/flashing/README.md)。
