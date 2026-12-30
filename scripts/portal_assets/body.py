"""页面 HTML 骨架（由 JS 注入 INITIAL_DATA 后渲染）。"""

BODY_HTML = r"""
<header>
  <div>
    <h1>📦 <span id="heroTitle">ZWRT 固件云编译中心</span>
      <span class="badge b-info">fxfall/ZWRT@master</span>
      <span class="badge b-ok">GitHub Actions 云编译</span>
    </h1>
    <p class="muted" id="heroSub" style="margin:.45rem 0 0">CarrolChen 的自用固件下载门户 · 基于 fxfall/ZWRT 云编译 · 发布到 GitHub Releases</p>
  </div>
  <div class="toolbar" style="margin:0">
    <a class="btn btn-sm" id="lnkRepo" target="_blank" rel="noopener">GitHub 仓库</a>
    <a class="btn btn-sm" id="lnkReleases" target="_blank" rel="noopener">全部 Releases</a>
    <a class="btn btn-sm" id="lnkActions" target="_blank" rel="noopener">Actions 构建记录</a>
    <a class="btn btn-sm" id="lnkSibling" target="_blank" rel="noopener">姊妹站 · U-Boot 引导中心</a>
  </div>
</header>

<button type="button" class="theme-fab" id="themeToggle" title="切换浅色 / 深色主题" aria-label="切换浅色 / 深色主题">🌙 深色</button>

<noscript>
  <div class="notice">本站点是数据内嵌的单页应用，需要启用 JavaScript 才能渲染机型表与下载按钮。你也可以直接打开 <a href="releases.json">releases.json</a> 或前往 GitHub Releases 下载。</div>
</noscript>
<div id="loadError" class="notice hidden"></div>

<div class="notice" id="topNotice"></div>

<h2>构建状态 <span class="muted small" id="generatedAt"></span></h2>
<div class="cards" id="statusCards"></div>

<h2>固件下载 <span class="muted small" id="deviceSummary"></span></h2>
<div class="toolbar">
  <div class="toolbar" id="deviceFilters" style="margin:0"></div>
</div>
<div class="toolbar">
  <input type="search" id="deviceSearch" placeholder="搜索机型 / slug / 芯片 / Wi-Fi（例：g7615、mt7916、zx279132、skyworth）" autocomplete="off">
  <span class="muted small" id="deviceCount"></span>
</div>
<div class="table-wrap">
  <table id="deviceTable">
    <thead>
      <tr>
        <th>机型 / Profile</th>
        <th>芯片与状态</th>
        <th>固件下载（最新产物）</th>
        <th>上游文档 / 来源</th>
      </tr>
    </thead>
    <tbody id="deviceTbody"></tbody>
  </table>
</div>
<p class="muted small hidden" id="deviceEmpty">没有匹配的机型，换个关键词或筛选条件试试。</p>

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
      <li>在本页下载对应机型的 <code>initramfs.itb</code>（内存引导包）。通过 3.3V USB-TTL 串口 + TFTP 把它引导进内存运行——此时闪存未被改动，断电即恢复原厂系统。</li>
      <li>进入临时系统后<strong>第一时间做只读备份</strong>（各 mtd 分区 / 原厂参数），按机型归档保存。</li>
      <li>在确认备份无误后，下载对应机型的 <code>sysupgrade.bin</code>（正式升级包），用 WinSCP（SCP 协议，<code>192.168.1.1</code>，用户 <code>root</code>）传到设备 <code>/tmp</code>，再在 SSH 终端执行：</li>
    </ol>
<pre><code>sysupgrade -n /tmp/carrolchen-zte-zx279133-&lt;机型 slug&gt;-squashfs-sysupgrade.bin</code></pre>
    <p class="muted small"><code>-n</code> 表示不保留原厂配置（首次从原厂迁移必须加）。设备会自动写入闪存并重启，等待 2~3 分钟即可。注意各机型的 SoC 前缀不同：G7615（V1，ZX279132 四核）的产物是 <code>carrolchen-zte-zx279132-zte_g7615-…</code>，其余 6 款是 <code>carrolchen-zte-zx279133-…</code>，以本页下载按钮给出的文件名为准（2026-12-26 之前的旧 Release 附件仍是 <code>zwrt-zte-…</code> 前缀，下载后按实际文件名执行即可）。</p>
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
    <h4>4. initramfs.itb 是什么？</h4>
    <p><code>initramfs.itb</code> 只运行在内存中，断电即恢复原状，不会写闪存。可用于：首次刷入前的临时系统、测试新固件、或闪存系统起不来时救砖。</p>
  </div>
</div>

<div class="tab-panel" id="guide-files">
  <div class="guide-box">
    <h4>Release 附件说明</h4>
    <div class="table-wrap">
      <table>
        <thead><tr><th>附件</th><th>说明</th></tr></thead>
        <tbody>
          <tr><td><code>carrolchen-zte-zx27913x-&lt;slug&gt;-squashfs-sysupgrade.bin</code></td><td>写闪存的正式升级包（squashfs rootfs + 内核），首次刷入与日常升级都用它。</td></tr>
          <tr><td><code>carrolchen-zte-zx27913x-&lt;slug&gt;-initramfs.itb</code></td><td>内存引导包：TTL / TFTP 加载进内存运行，不写闪存，断电即恢复。</td></tr>
          <tr><td><code>carrolchen-&lt;wifi-fttr|wifi-only|nowifi&gt;-&lt;slug&gt;-rootfs.cpio.gz</code></td><td>第 3 阶段按组内机型用 ImageBuilder 组装的 rootfs 归档（每款机型各一份），供研究或手工打包使用。</td></tr>
          <tr><td><code>carrolchen-zte-zx27913x-&lt;slug&gt;.manifest</code></td><td>对应机型本次构建安装的全部软件包与版本清单。</td></tr>
          <tr><td><code>profiles.json</code></td><td>目标平台的 profile / 镜像元数据（3 组配置的 7 款机型合并为一份）。</td></tr>
          <tr><td><code>carrolchen-&lt;wifi-fttr|wifi-only|nowifi&gt;-config.buildinfo</code> / <code>…-feeds.buildinfo</code> / <code>…-version.buildinfo</code></td><td>三组配置各自的 .config 摘要、feeds 版本与版本标识。</td></tr>
          <tr><td><code>sha256sums</code></td><td>全部固件、共用插件包与附件的 SHA256 校验清单（该文件没有扩展名，发布前统一重算）。</td></tr>
          <tr><td><code>carrolchen-kmods-packages.tar.zst</code></td><td>第 2 阶段 <code>shared-plugins</code> 以 <code>all_kmods=true</code> 一次编译出的全量内核模块归档（三组固件共用一份）；解压后为 <code>packages/</code> 目录，内含全部 kmod <code>.ipk</code>，第 3 阶段组装时直接复用、不重新编译。</td></tr>
          <tr><td><code>carrolchen-plugins-packages.tar.zst</code></td><td>第 2 阶段一次编译出的全部通用插件 ipk 归档（base / packages / luci / routing / telephony 等，三组共用一份）；解压后为 <code>aarch64_cortex-a53/</code> 目录，第 3 阶段组装时直接复用、不重新编译。</td></tr>
        </tbody>
      </table>
    </div>
    <p class="muted small">附件文件名前缀：2026-12-26 起新构建的固件/元数据附件统一用 <code>carrolchen-</code> 前缀（由 build.yml 在「Collect artifacts」步骤把 OpenWrt 原生的 <code>zwrt-</code> 文件名改名而来，固件内部版本标识不变）；此前旧 Release 的附件仍保留 <code>zwrt-</code> 前缀，本页两种前缀都能识别。</p>
    <h4>Release / Tag 命名规则</h4>
    <p>当前命名：<code>zwrt-&lt;YYYYMMDD&gt;-&lt;上游短 SHA&gt;</code>，例如 <code>zwrt-20261225-f12059a</code>：</p>
    <ul>
      <li><code>YYYYMMDD</code>：克隆 <code>fxfall/ZWRT@master</code> 时的<strong>北京时间日期</strong>（不是 Release 的发布时间）。</li>
      <li>短 SHA：当次编译所用的 <code>fxfall/ZWRT@master</code> 提交（如 <code>f12059a</code>），与 Release 正文 <code>- Source: fxfall/ZWRT@master (f12059a)</code> 一致。</li>
      <li>该命名格式后续可能会调整；本页与 <code>scripts/build_pages_site.py</code> 顶部把解析规则集中在 <code>TAG_RE</code> / <code>ASSET_RE</code> / <code>SOURCE_RE</code> 三个正则里，改命名只需改这里。</li>
    </ul>
    <h4>为什么只有 7 款机型能下载？</h4>
    <p>本仓库按硬件能力拆分为三份配置，并由 <code>build.yml</code> 按严格四阶段执行：<strong>第 1 阶段</strong>由 <code>sync.yml</code> 检测上游有推送后只调用一次 <code>build.yml</code>，<code>prepare</code> job 锁定上游完整 SHA / 短 SHA / Tag；<strong>第 2 阶段</strong>先用 <code>configs/my_shared.config</code> 以 <code>all_kmods=true</code> + ImageBuilder 一次编译全部共用插件、全量 kmods 与镜像封装（只编译一次，插件产物为 <code>carrolchen-kmods-packages.tar.zst</code> 与 <code>carrolchen-plugins-packages.tar.zst</code>）；<strong>第 3 阶段</strong>等第 2 阶段完成后，三组配置<strong>同时并发</strong>，解包 ImageBuilder 封装并把第 2 阶段已编好的 ipk 放入其中，按组内机型逐个组装各自固件（不再重复编包）：<code>configs/my_wifi_fttr.config</code>（有 WiFi + 下联光口组 4 款：G7615 V1 / G7615AV5 / G7615V2 / G7715V5）、<code>configs/my_wifi_only.config</code>（只有 WiFi 无下联光口组 1 款：F7615TV3）、<code>configs/my_nowifi.config</code>（无 WiFi + 无下联光口组 2 款：SG350H / F7005MV3）；<strong>第 4 阶段</strong>合并发布同一个 Release。只勾选了维护者名下实机对应的 7 个 profile，因此其余机型在表中只展示上游适配状态与文档、没有下载按钮。需要别的机型：fork 本仓库 → 按机型能力在对应的分组配置里加上 <code>CONFIG_TARGET_DEVICE_zte_zx279133_DEVICE_&lt;slug&gt;=y</code> → 在 Actions 页手动触发 <code>Build ZWRT Firmware</code>（<code>workflow_dispatch</code>）。</p>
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
"""
