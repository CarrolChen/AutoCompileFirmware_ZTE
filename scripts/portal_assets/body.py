"""页面 HTML 骨架（由 JS 注入 INITIAL_DATA 后渲染）。"""

BODY_HTML = r"""
<div class="wrap">
<header>
  <div class="hero-main">
    <h1 class="hero-title">📦 <span id="heroTitle">ZWRT 固件云编译中心</span></h1>
    <p class="hero-sub" id="heroSub">CarrolChen 的自用固件下载门户 · 基于 fxfall/ZWRT 云编译 · 发布到 GitHub Releases</p>
    <div class="badges">
      <span class="badge blue">上游源 fxfall/ZWRT@master</span>
      <span class="badge green">GitHub Actions 云编译</span>
      <span class="badge">版本标识 V0.0.0.1</span>
    </div>
  </div>
  <div class="toolbar header-toolbar">
    <button class="btn" id="themeToggle" type="button" title="切换浅色 / 深色">🌙 深色</button>
    <a class="btn" id="lnkRepo" target="_blank" rel="noopener">GitHub 仓库</a>
    <a class="btn primary" id="lnkReleases" target="_blank" rel="noopener">全部 Releases</a>
    <a class="btn" id="lnkActions" target="_blank" rel="noopener">Actions 构建记录</a>
    <a class="btn" id="lnkSibling" target="_blank" rel="noopener">姊妹站 · U-Boot 引导中心</a>
  </div>
</header>

<noscript>
  <div class="notice">本站点是数据内嵌的单页应用，需要启用 JavaScript 才能渲染机型表与下载按钮。你也可以直接打开 <a href="releases.json">releases.json</a> 或前往 GitHub Releases 下载。</div>
</noscript>
<div id="loadError" class="notice hidden"></div>

<div class="notice" id="topNotice"></div>

<section aria-labelledby="overview-title">
  <div class="section-head">
    <div>
      <h2 id="overview-title">基础信息与构建状态 <span class="muted small" id="generatedAt"></span></h2>
      <p>上游实时比对、当前发布概况与编译策略</p>
    </div>
  </div>
  <div class="cards" id="statusCards"></div>
</section>

<!-- ===== 已持有机型编译清单（优先展示） ===== -->
<section aria-labelledby="devices-title">
  <div class="section-head">
    <div>
      <h2 id="devices-title">已持有机型编译清单</h2>
      <p id="ownedSub">优先展示本次参与编译的已持有实机；profile / vendor / model / subtarget 与上游 fxfall/ZWRT 保持一致，WiFi / 下联光 / 语音按上游硬件规格标注</p>
    </div>
    <span class="muted small" id="deviceSummary"></span>
  </div>
  <div class="notice">
    <span>ℹ️</span>
    <div>本表优先展示维护者<strong>已持有实机</strong>，最后一列为<strong>固件链接</strong>：已发布 Release 的机型显示可点击的下载按钮与 <strong>release</strong> 链接，尚未发布的机型显示“未发布”。<strong>WiFi / 下联光 / 语音</strong> 列依据上游 fxfall/ZWRT 机型硬件规格标注，反映机器本体是否具备对应硬件；其中“语音”仅表示硬件存在性，不代表当前固件已适配语音功能。</div>
  </div>
  <div class="toolbar-row">
    <span class="muted small" id="deviceCount">共 0 款机型</span>
    <div class="toolbar-actions">
      <button class="btn small-btn" id="resetFilters" type="button" disabled>↺ 重置筛选</button>
    </div>
  </div>
  <div class="table-wrap">
    <table id="deviceTable">
      <thead>
        <tr>
          <th>Model</th>
          <th>Name</th>
          <th>WiFi / 下联光 / 语音</th>
          <th>Profile</th>
          <th>Vendor</th>
          <th>Subtarget</th>
          <th>固件链接</th>
        </tr>
        <tr class="filter-row">
          <th><select class="field-filter" data-group="owned" data-field="model" aria-label="按 Model 筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="name" aria-label="按 Name 筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="capability" aria-label="按 WiFi、下联光与语音筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="profile" aria-label="按 Profile 筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="vendor" aria-label="按 Vendor 筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="subtarget" aria-label="按 Subtarget 筛选"></select></th>
          <th><select class="field-filter" data-group="owned" data-field="release" aria-label="按发布状态筛选"></select></th>
        </tr>
      </thead>
      <tbody id="deviceTbody"></tbody>
    </table>
  </div>
  <p class="muted small hidden" id="deviceEmpty">没有符合当前筛选条件的机型</p>
</section>

<!-- ===== 未持有机型编译清单 ===== -->
<section aria-labelledby="unowned-title">
  <div class="section-head">
    <div>
      <h2 id="unowned-title">未持有机型编译清单</h2>
      <p id="unownedSub">上游其余未持有、未实机验证机型；不参与当前已持有机型编译批次，WiFi / 下联光 / 语音同样按上游硬件规格标注</p>
    </div>
    <span class="muted small" id="unownedSummary"></span>
  </div>
  <div class="notice">
    <span>ℹ️</span>
    <div>以下机型目前<strong>未持有、未实机验证</strong>，仅作为上游适配机型参考完整列出，不参与当前已持有机型的编译与发布流程；后续如补充实机可再纳入编译清单。</div>
  </div>
  <div class="toolbar-row">
    <span class="muted small" id="unownedCount">共 0 款机型</span>
    <div class="toolbar-actions">
      <button class="btn small-btn" id="resetUnownedFilters" type="button" disabled>↺ 重置筛选</button>
    </div>
  </div>
  <div class="table-wrap">
    <table id="unownedTable">
      <thead>
        <tr>
          <th>Model</th>
          <th>Name</th>
          <th>WiFi / 下联光 / 语音</th>
          <th>Profile</th>
          <th>Vendor</th>
          <th>Subtarget</th>
          <th>固件链接</th>
        </tr>
        <tr class="filter-row">
          <th><select class="field-filter" data-group="unowned" data-field="model" aria-label="按 Model 筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="name" aria-label="按 Name 筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="capability" aria-label="按 WiFi、下联光与语音筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="profile" aria-label="按 Profile 筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="vendor" aria-label="按 Vendor 筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="subtarget" aria-label="按 Subtarget 筛选"></select></th>
          <th><select class="field-filter" data-group="unowned" data-field="release" aria-label="按发布状态筛选"></select></th>
        </tr>
      </thead>
      <tbody id="unownedTbody"></tbody>
    </table>
  </div>
  <p class="muted small hidden" id="unownedEmpty">没有符合当前筛选条件的机型</p>
</section>

<h2>共享附件（校验 / 元数据 / 共用插件与内核模块） <span class="muted small" id="sharedSummary"></span></h2>
<div class="cards" id="sharedCards"></div>

<h2>刷机与使用指南</h2>
<div class="tabs" id="guideTabs">
  <button type="button" class="btn btn-sm active" data-tab="guide-first">首次刷入 · TTL / TFTP</button>
  <button type="button" class="btn btn-sm" data-tab="guide-upgrade">日常升级 · LuCI / SSH</button>
  <button type="button" class="btn btn-sm" data-tab="guide-files">文件说明与 Release 命名</button>
</div>

<div class="tab-panel active" id="guide-first">
  <div class="guide-box">
    <div class="callout"><strong>安全红线：</strong>TTL 只接 GND / TX / RX（3.3V 电平），<strong>严禁接 VCC 电源脚</strong>；动手前务必先备份原厂全部分区，<strong>严禁擦写原厂校准分区</strong>（wlan / parameter tags / usercfg 等，每台机器唯一）。</div>
    <ol>
      <li>先读上游 <a id="lnkFlashingDoc" target="_blank" rel="noopener">docs/flashing/README.md（刷机安全须知与分区方案）</a>，再按你的机型打开对应的上游刷机教程（下方按「我的实机」列出）。</li>
      <li>在本页下载对应机型的内存引导包（ZTE ZX279133/ZX279132 机型为 <code>initramfs.itb</code>，ZX279128 Z500 为 <code>initramfs.uImage</code>）。通过 3.3V USB-TTL 串口 + TFTP 把它引导进内存运行——此时闪存未被改动，断电即恢复原厂系统。</li>
      <li>进入临时系统后<strong>第一时间做只读备份</strong>（各 mtd 分区 / 原厂参数），按机型归档保存。</li>
      <li>在确认备份无误后，下载对应机型的 <code>sysupgrade.bin</code>（正式升级包），用 WinSCP（SCP 协议，<code>192.168.1.1</code>，用户 <code>root</code>）传到设备 <code>/tmp</code>，再在 SSH 终端执行：</li>
    </ol>
<pre><code>sysupgrade -n /tmp/carrolchen-zte-zx279133-&lt;机型 slug&gt;-squashfs-sysupgrade.bin</code></pre>
    <p class="muted small"><code>-n</code> 表示不保留原厂配置（首次从原厂迁移必须加）。设备会自动写入闪存并重启，等待 2~3 分钟即可。注意各机型的处理器前缀不同：ZX279132 机型（G7615/G7615A/HX5-FM1Pro 等）产物为 <code>carrolchen-zte-zx279132-…</code>，ZX279133 机型为 <code>carrolchen-zte-zx279133-…</code>，ZX279128 Z500 为 <code>carrolchen-zx279128-zte_zxhn-z500-…</code>，以本页下载按钮给出的文件名为准（2026-12-26 之前的旧 Release 附件仍是 <code>zwrt-zte-…</code> 前缀，下载后按实际文件名执行即可）。</p>
    <h4>我的实机 · 上游刷机教程</h4>
    <div class="chips" id="ownedDocs"></div>
  </div>
</div>

<div class="tab-panel" id="guide-upgrade">
  <div class="guide-box">
    <h4>1. 刷前校验（可选但推荐）</h4>
    <p>在下载目录执行（<code>sha256sums</code> 文件没有扩展名，Windows 可用 <code>certutil -hashfile &lt;文件&gt; SHA256</code> 对照清单里的对应行）：</p>
<pre><code>sha256sum -c sha256sums --ignore-missing</code></pre>
    <h4>2. LuCI 网页升级（推荐）</h4>
    <p>登录 LuCI → <b>系统 → 备份 / 升级 → 刷写新固件</b> → 选择 <code>…-squashfs-sysupgrade.bin</code>。同系版本之间升级可保留配置；跨大版本或遇到异常时请取消「保留配置」。</p>
    <h4>3. SSH 命令行升级</h4>
<pre><code># 同系版本升级（保留配置）
sysupgrade /tmp/carrolchen-zte-zx279133-&lt;机型 slug&gt;-squashfs-sysupgrade.bin

# 不保留配置（跨版本 / 配置异常时）
sysupgrade -n /tmp/carrolchen-zte-zx279133-&lt;机型 slug&gt;-squashfs-sysupgrade.bin</code></pre>
    <p class="muted small">旧 Release（2026-12-26 之前）的附件名仍是 <code>zwrt-zte-…</code> 前缀，把上面命令里的文件名换成你实际下载的文件即可。</p>
    <h4>4. initramfs.itb / initramfs.uImage 是什么？</h4>
    <p>两者都是内存引导包：ZTE ZX279133/ZX279132 机型使用 FIT 格式 <code>initramfs.itb</code>，ZX279128 Z500 使用 legacy uImage 格式 <code>initramfs.uImage</code>。它们只运行在内存中，断电即恢复原状，不会写闪存，可用于首次刷入前的临时系统、测试新固件、或闪存系统起不来时救砖。</p>
  </div>
</div>

<div class="tab-panel" id="guide-files">
  <div class="guide-box">
    <h4>Release 附件说明</h4>
    <div class="table-wrap">
      <table>
        <thead><tr><th>附件</th><th>说明</th></tr></thead>
        <tbody>
          <tr><td><code>carrolchen-&lt;target&gt;-&lt;slug&gt;-squashfs-sysupgrade.bin</code></td><td>写闪存的正式升级包（squashfs rootfs + 内核）；<code>target</code> 为 <code>zte-zx279133</code> / <code>zte-zx279132</code> / <code>zx279128</code>。首次刷入与日常升级都用它（仅输出内存版的机型除外）。</td></tr>
          <tr><td><code>carrolchen-zte-zx27913x-&lt;slug&gt;-initramfs.itb</code> / <code>carrolchen-zx279128-zte_zxhn-z500-initramfs.uImage</code></td><td>内存引导包：ZTE ZX279133/ZX279132 为 FIT <code>.itb</code>，ZX279128 Z500 为 uImage <code>.uImage</code>；由 <code>scripts/build_initramfs_itb.sh</code> 逐机型组装，TTL / TFTP 加载进内存运行，不写闪存。</td></tr>
          <tr><td><code>carrolchen-&lt;wifi|nowifi&gt;-&lt;slug&gt;-rootfs.cpio.gz</code></td><td>第 3 阶段按机型用 ImageBuilder 组装的 rootfs 归档（每款机型各一份，<code>wifi|nowifi</code> 表示该机型是否含 WiFi），供研究或手工打包使用。</td></tr>
          <tr><td><code>carrolchen-zte-zx27913x-&lt;slug&gt;.manifest</code></td><td>对应机型本次构建安装的全部软件包与版本清单。</td></tr>
          <tr><td><code>profiles.json</code></td><td>三个目标平台的 profile / 镜像元数据（全部 34 款机型合并为一份）。</td></tr>
          <tr><td><code>carrolchen-&lt;wifi|nowifi&gt;-&lt;slug&gt;-config.buildinfo</code> / <code>…-feeds.buildinfo</code> / <code>…-version.buildinfo</code></td><td>每款机型的统一配置（<code>my_shared.config</code>）摘要、feeds 版本与版本标识；另含按目标平台的 <code>carrolchen-&lt;target&gt;-feeds.buildinfo</code> / <code>-version.buildinfo</code>。</td></tr>
          <tr><td><code>sha256sums</code></td><td>全部固件、共用插件包与附件的 SHA256 校验清单（该文件没有扩展名，发布前统一重算）。</td></tr>
          <tr><td><code>carrolchen-kmods-packages.tar.zst</code> / <code>…-zx279132.tar.zst</code> / <code>…-zx279128.tar.zst</code></td><td>第 2 阶段 <code>shared-plugins</code> 按三个 target 底座并行编译的全量内核模块归档（同目标架构共用一份）；解压后为 <code>packages/</code> 目录，内含全部 kmod <code>.ipk</code>，第 3 阶段组装时直接复用、不重新编译。</td></tr>
          <tr><td><code>carrolchen-plugins-packages.tar.zst</code> / <code>…-zx279132.tar.zst</code> / <code>…-zx279128.tar.zst</code></td><td>第 2 阶段按三个 target 底座并行编译出的全部通用插件 ipk 归档（base / packages / luci / routing / telephony 等，同目标架构共用一份）；第 3 阶段组装时直接复用、不重新编译。</td></tr>
        </tbody>
      </table>
    </div>
    <p class="muted small">附件文件名前缀：2026-12-26 起新构建的固件/元数据附件统一用 <code>carrolchen-</code> 前缀（由 <code>firmware.yaml</code> 在「Collect artifacts」步骤把 OpenWrt 原生的 <code>zwrt-</code> 文件名改名而来，固件内部版本标识不变）；此前旧 Release 的附件仍保留 <code>zwrt-</code> 前缀，本页两种前缀都能识别。</p>
    <h4>Release / Tag 命名规则</h4>
    <p>当前命名：<code>zwrt-&lt;YYYYMMDD&gt;-&lt;上游短 SHA&gt;</code>，例如 <code>zwrt-20261225-f12059a</code>：</p>
    <ul>
      <li><code>YYYYMMDD</code>：克隆 <code>fxfall/ZWRT@master</code> 时的<strong>北京时间日期</strong>（不是 Release 的发布时间）。</li>
      <li>短 SHA：当次编译所用的 <code>fxfall/ZWRT@master</code> 提交（如 <code>f12059a</code>），与 Release 正文 <code>- Source: fxfall/ZWRT@master (f12059a)</code> 一致。</li>
      <li>该命名格式后续可能会调整；本页与 <code>scripts/build_pages_site.py</code> 顶部把解析规则集中在 <code>TAG_RE</code> / <code>ASSET_RE</code> / <code>SOURCE_RE</code> 三个正则里，改命名只需改这里。</li>
    </ul>
    <h4>构建流程与 34 款机型</h4>
    <p>本仓库由 <code>.github/workflows/build.yaml</code>（<code>01. Build</code>）作为总入口统一调度：先调用 <code>.github/workflows/sync.yaml</code>（<code>02. Sync</code>）检查 <code>fxfall/ZWRT@master</code> 是否有新提交；只有上游有新提交、上游主动推送或手动强制触发时才继续，调用 <code>.github/workflows/firmware.yaml</code>（<code>03. Firmware</code>）按严格四阶段执行，无更新则跳过编译。Firmware 四阶段：<strong>第 1 阶段</strong><code>prepare</code> 使用 Sync 输出的上游完整 SHA / 短 SHA / Tag 并生成两批并行矩阵；<strong>第 2 阶段</strong><code>shared-plugins</code> 按 <code>zte/zx279133</code>、<code>zte/zx279132</code>、<code>zx279128/generic</code> 三个 target 底座并行编译共用基础，统一使用 <code>configs/my_shared.config</code>，保留最大线程数、实时进度百分比、ccache/dl 缓存加速与断点续编 artifact；<strong>第 3 阶段</strong>只做 ImageBuilder 封装（不再编译软件包），先并行封装 <code>owned=true</code> 的 7 款已持有实机，全部成功后并行封装 <code>owned=false</code> 的 27 款未持有、未实机验证机型，<code>scripts/build_initramfs_itb.sh</code> 为全部 34 款机型映射并组装内存引导镜像；封装阶段仅依据 <code>configs/device_models_config.json</code> 的 <code>wifi</code> 字段过滤 WiFi 驱动/依赖/LuCI（<code>wifi=false</code> 剔除 WiFi 相关包，不再使用三份分组配置），两批均输出并发封装进度百分比；<strong>第 4 阶段</strong><code>publish</code> 合并全部 34 款产物并发布同一个 Release，随后由 <code>deploy-portal</code> 调用 <code>04. Pages</code>（<code>pages.yaml</code>）自动重建并部署本下载门户。当前全部 34 款机型均已纳入编译配置（7 款已持有实机 + 27 款未持有、未实机验证），是否产出 sysupgrade 以各机型上游 profile 限制为准。</p>
  </div>
</div>

<h2>Release 历史 <span class="muted small" id="relSummary"></span></h2>
<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>Release / Tag</th>
        <th>上游提交</th>
        <th>Tag 日期</th>
        <th>附件</th>
        <th>已构建机型</th>
        <th>发布时间（北京时间）</th>
        <th>校验清单</th>
      </tr>
    </thead>
    <tbody id="relTbody"></tbody>
  </table>
</div>

<h2>最新 Release 全量文件浏览器 <span class="muted small" id="assetSummary"></span></h2>
<div class="toolbar">
  <input type="search" id="assetSearch" placeholder="筛选文件名（例：g7615、initramfs、buildinfo、sha256）" autocomplete="off">
  <span class="muted small" id="assetCount"></span>
</div>
<div id="assetGroups"></div>

<footer id="siteFooter"></footer>
</div>
"""
