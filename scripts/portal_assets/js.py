"""前端逻辑：状态卡 / 机型表 / 筛选搜索 / 指南标签页 / Release 历史 / 文件浏览器 / 深浅色主题。"""

JS = r"""
(function () {
  'use strict';

  var DATA = window.INITIAL_DATA || null;
  var CURRENT = null;
  var state = { filter: 'all', q: '', assetQ: '' };

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function fmtTime(iso) {
    if (!iso) return '—';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    try {
      var parts = new Intl.DateTimeFormat('zh-CN', {
        timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', hour12: false
      }).formatToParts(d);
      var o = {};
      parts.forEach(function (p) { o[p.type] = p.value; });
      return o.year + '-' + o.month + '-' + o.day + ' ' + o.hour + ':' + o.minute;
    } catch (e) {
      return d.toISOString().slice(0, 16).replace('T', ' ');
    }
  }

  function fmtTagDate(d) {
    var v = String(d == null ? '' : d);
    if (/^\d{8}$/.test(v)) return v.slice(0, 4) + '-' + v.slice(4, 6) + '-' + v.slice(6, 8);
    return v || '—';
  }

  /* ---------------- 主题 ---------------- */
  var THEME_KEY = 'zwrt-portal-theme';

  function applyTheme(t) {
    var dark = t === 'dark';
    if (dark) document.documentElement.setAttribute('data-theme', 'dark');
    else document.documentElement.removeAttribute('data-theme');
    var b = $('#themeToggle');
    if (b) b.textContent = dark ? '☀️ 浅色' : '🌙 深色';
  }

  function initTheme() {
    var t = 'light';
    try {
      t = localStorage.getItem(THEME_KEY) || 'light';
    } catch (e) { /* ignore */ }
    applyTheme(t);
    var b = $('#themeToggle');
    if (b) b.addEventListener('click', function () {
      var cur = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
      var next = cur === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* ignore */ }
    });
  }

  /* ---------------- 常量表 ---------------- */
  var SOC_CLS = { zx279133: 'b-info', zx279132: 'b-purple', zx279128: 'b-tag' };
  var UP_CLS = { verified: 'b-ok', partial: 'b-warn', testing: 'b-info', ram_only: 'b-purple' };
  var UP_ICON = { verified: '🟢', partial: '🟡', testing: '🔵', ram_only: '🧪' };
  var CAT_LABEL = {
    'router': '路由器 · 无光纤口',
    'pon-nowifi': '光猫 · 无 Wi-Fi',
    'pon-wifi': 'Wi-Fi 光猫 / FTTR'
  };
  var FILTERS = [
    { id: 'all', label: '全部', fn: function () { return true; } },
    { id: 'owned', label: '★ 我的实机', fn: function (d) { return !!d.owned; } },
    { id: 'verified', label: '上游已验证', fn: function (d) { return d.upstream_status === 'verified'; } },
    { id: 'zx279133', label: 'ZX279133', fn: function (d) { return d.soc === 'zx279133'; } },
    { id: 'zx279132', label: 'ZX279132', fn: function (d) { return d.soc === 'zx279132'; } },
    { id: 'other', label: '其它芯片', fn: function (d) { return d.soc !== 'zx279133' && d.soc !== 'zx279132'; } }
  ];
  var SHARED_INFO = {
    sha256: { label: 'SHA256 校验清单', hint: '在同目录执行 <code>sha256sum -c sha256sums --ignore-missing</code> 即可校验下载的固件是否完整。' },
    manifest: { label: '软件包清单（.manifest）', hint: '该目标平台本次构建安装的全部软件包与版本号。' },
    profiles: { label: 'profiles.json', hint: '目标平台 profile / 镜像元数据。' },
    buildinfo: { label: '构建信息（.buildinfo）', hint: '本次实际生效的 CONFIG_* 配置摘要、feeds 或版本标识。' },
    rootfs: { label: 'rootfs 归档（rootfs.cpio.gz）', hint: '各机型共用的根文件系统归档，供研究或手工打包使用。' },
    kmods: { label: '全量内核模块归档（kmods）', hint: '第 2 阶段 shared-plugins 以 all_kmods=true 一次编译产出，同目标架构固件共用一份。' },
    plugins: { label: '共用插件包归档（plugins）', hint: '第 2 阶段 shared-plugins 一次编译出的全部通用插件 ipk，同目标架构固件共用一份。' },
    other: { label: '其他附件', hint: 'Release 附件。' }
  };
  var ASSET_GROUPS = [
    { id: 'sysupgrade', title: '正式升级包 · squashfs-sysupgrade.bin（写闪存，首次刷入 / 日常升级用）' },
    { id: 'initramfs', title: '内存引导包 · initramfs.itb（ZTE）/ initramfs.uImage（ZX279128 Z500）（TTL / TFTP 内存启动，不写闪存）' },
    { id: 'rootfs', title: 'rootfs 归档' },
    { id: 'meta', title: '构建元数据与校验' },
    { id: 'plugins', title: '共用插件包归档（第 2 阶段 all_kmods 构建产出，同目标架构共用）' },
    { id: 'kmods', title: '全量内核模块归档（第 2 阶段产出，同目标架构共用）' },
    { id: 'other', title: '其他附件' }
  ];

  /* ---------------- 顶部 / 链接 ---------------- */
  function renderHeader(data) {
    var m = data.meta;
    var st = m.stats || {};
    document.title = m.title + ' · ' + m.maintainer + ' 的固件下载门户';
    $('#heroTitle').textContent = m.title;
    $('#heroSub').textContent = m.maintainer + ' 的自用固件下载门户 · 上游 ' + m.upstream_repo + '@' + m.upstream_branch +
      ' · 共 ' + (st.total_devices || 0) + ' 款 ZWRT 支持机型，其中我的实机 ' + (st.owned_devices || 0) + ' 款已实机、本仓库已编译 ' + (st.built_devices || 0) + ' 款';
    $('#lnkRepo').href = m.builder_url;
    $('#lnkReleases').href = m.builder_releases_url;
    $('#lnkActions').href = m.builder_actions_url;
    $('#lnkSibling').href = m.sibling_site;
    $('#lnkFlashingDoc').href = m.upstream_flashing_doc;
    $('#generatedAt').textContent = '数据生成于 ' + fmtTime(m.generated_at) + '（北京时间）';

    var upc = st.upstream_status_counts || {};
    var unowned = Math.max(0, (st.total_devices || 0) - (st.owned_devices || 0));
    $('#topNotice').innerHTML =
      '<strong>构建说明：</strong>本仓库由维护者 ' + esc(m.maintainer) + ' 云编译，配置覆盖全部 ' + (st.total_devices || 34) + ' 款 ZWRT 支持机型：第一批优先并行编译 <strong>' + (st.owned_devices || 7) + ' 款已持有实机</strong>，随后并行编译 ' + unowned + ' 款未持有、未实机验证机型。' +
      '第 2 阶段保留 3 个 target 底座（zte/zx279133、zte/zx279132、zx279128/generic）并行编译统一 <code>configs/my_shared.config</code>；第 3 阶段按 <code>configs/device_models_config.json</code> 的 <code>wifi</code> 字段过滤 WiFi 驱动、依赖与 LuCI（<code>wifi=false</code> 不编入 WiFi 包）。' +
      '第 4 阶段统一发布 Release，并在发布完成后自动调用 <code>Pages</code> 更新本页。' +
      '“上游已验证 / 部分可用 / 测试中 / 仅内存版”是上游社区适配状态（🟢 ' + (upc.verified || 0) + ' · 🟡 ' + (upc.partial || 0) + ' · 🔵 ' + (upc.testing || 0) + ' · 🧪 ' + (upc.ram_only || 0) + '），不代表维护者持有真机；带 <span class="badge b-ok">★ 我的实机</span> 徽章的 ' + (st.owned_devices || 0) + ' 款才是维护者手里的机器。' +
      '刷机有风险：动手前请先读 <a href="' + esc(m.upstream_flashing_doc) + '" target="_blank" rel="noopener">上游刷机安全须知</a>，TTL 严禁接 VCC，严禁擦写原厂校准分区。';
  }

  /* ---------------- 状态卡 ---------------- */
  function remoteParts(data) {
    var m = data.meta;
    var ru = m.remote_upstream || {};
    var built = String(m.upstream_sha || m.latest_tag_sha || '');
    var same = !!(ru.ok && ru.sha && built && String(ru.sha).toLowerCase().indexOf(built.toLowerCase()) === 0);
    var valHtml, badge, sub, compareUrl;
    if (ru.ok && ru.sha) {
      valHtml = '<a href="' + esc(ru.url) + '" target="_blank" rel="noopener"><code>' + esc(ru.short || ru.sha) + '</code></a>';
      badge = same ? '<span class="badge b-ok">✓ 与上游最新一致</span>' : '<span class="badge b-warn">↑ 上游有新提交</span>';
      sub = esc(ru.message || '（无提交说明）') + '<br>提交时间：' + esc(fmtTime(ru.date)) + '（北京时间）';
      if (!same) {
        sub += '<br>本页固件基于 <code>' + esc(m.upstream_sha_short || built) + '</code>，上游已前进到 <code>' + esc(ru.short || ru.sha) + '</code>（等待 Sync 定时检测，有更新时由 Build 调用 Firmware 重新编译）。';
      }
      compareUrl = same ? m.upstream_commits_url
        : ('https://github.com/' + m.upstream_repo + '/compare/' + encodeURIComponent(built) + '...' + encodeURIComponent(ru.short || ru.sha));
    } else {
      valHtml = '<span class="muted">—</span>';
      badge = '<span class="badge b-tag">暂时无法实时检查</span>';
      sub = '实时检查失败：' + esc(ru.error || '未知原因') + '<br>可点击下方按钮重试，或直接打开上游提交记录。';
      compareUrl = m.upstream_commits_url;
    }
    return { valHtml: valHtml, badge: badge, sub: sub, compareUrl: compareUrl, same: same };
  }

  function renderCards(data) {
    var m = data.meta;
    var st = m.stats || {};
    var host = $('#statusCards');

    // 卡 1：最新固件的上游提交
    var sha = m.upstream_sha || m.latest_tag_sha || '';
    var shaHtml = sha
      ? '<a href="https://github.com/' + esc(m.upstream_repo) + '/commit/' + esc(sha) + '" target="_blank" rel="noopener"><code>' + esc(sha) + '</code></a>'
      : '<span class="muted">—</span>';
    var cardA = '<div class="card">' +
      '<div class="card-title">最新固件的上游提交 · ' + esc(m.upstream_repo) + '</div>' +
      '<div class="card-val">' + shaHtml +
      ' <span class="badge b-info">' + esc(m.upstream_branch_recorded || m.upstream_branch) + '</span>' +
      (m.latest_tag_date ? ' <span class="badge b-ok">' + esc(fmtTagDate(m.latest_tag_date)) + '</span>' : '') +
      '</div>' +
      '<div class="card-sub">来源 Release：<a href="' + esc(m.latest_release_url) + '" target="_blank" rel="noopener">' + esc(m.latest_tag) + '</a><br>' +
      '发布时间：' + esc(fmtTime(m.latest_published_at)) + '（北京时间）<br>' +
      (m.upstream_sha_source === 'release-body'
        ? 'SHA 取自 Release 正文的 <code>Source:</code> 字段' + (sha.length < 40 ? '（Release 正文只记录了 ' + sha.length + ' 位短 SHA）' : '')
        : 'SHA 取自 Release tag') + '</div></div>';

    // 卡 2：上游最新提交（实时）
    var rp = remoteParts(data);
    var cardB = '<div class="card">' +
      '<div class="card-title">上游最新提交（实时比对 · ' + esc(m.upstream_repo + '@' + m.upstream_branch) + '）</div>' +
      '<div class="card-val">' + rp.valHtml + ' ' + rp.badge + '</div>' +
      '<div class="card-sub">' + rp.sub + '</div>' +
      '<div class="toolbar" style="margin:.6rem 0 0">' +
      '<button type="button" class="btn btn-sm" id="remoteRefresh">↻ 刷新检查</button>' +
      '<a class="btn btn-sm" target="_blank" rel="noopener" href="' + esc(rp.compareUrl) + '">' + (rp.same ? '上游提交记录 ↗' : '对比改动 ↗') + '</a>' +
      '</div></div>';

    // 卡 3：本仓库最新 Release
    var cardC = '<div class="card">' +
      '<div class="card-title">本仓库最新 Release（固件产物）</div>' +
      '<div class="card-val"><a href="' + esc(m.latest_release_url) + '" target="_blank" rel="noopener">' + esc(m.latest_tag) + '</a>' +
      ' <span class="badge b-info">' + (st.latest_assets_count || 0) + ' 个附件</span></div>' +
      '<div class="card-sub">发布时间：' + esc(fmtTime(m.latest_published_at)) + '（北京时间）<br>' +
      '已编译机型：<b>' + (st.built_devices || 0) + '</b> 款（其中我的实机 ' + (st.built_owned_devices || 0) + ' / ' + (st.owned_devices || 0) + ' 款）<br>' +
      '机型清单：' + (st.total_devices || 0) + ' 款 ZWRT 支持机型 · 配置：<code>' + esc(m.config_file) + '</code></div></div>';

    host.innerHTML = cardA + cardB + cardC;

    var btn = $('#remoteRefresh');
    if (btn) btn.addEventListener('click', function () {
      btn.disabled = true; btn.textContent = '检查中…';
      fetch('https://api.github.com/repos/' + m.upstream_repo + '/commits/' + m.upstream_branch, {
        headers: { 'Accept': 'application/vnd.github+json' }
      }).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      }).then(function (c) {
        var csha = c.sha || '';
        var cm = c.commit || {};
        m.remote_upstream = {
          ok: true, sha: csha, short: csha.slice(0, 7),
          message: String((cm.message || '').split('\n')[0] || '').slice(0, 160),
          date: (cm.committer || cm.author || {}).date || '',
          url: c.html_url || ('https://github.com/' + m.upstream_repo + '/commit/' + csha)
        };
        renderCards(data);
      }).catch(function (err) {
        m.remote_upstream = { ok: false, error: err && err.message ? err.message : String(err) };
        renderCards(data);
      });
    });
  }

  /* ---------------- 固件下载表 ---------------- */
  function deviceHaystack(d) {
    return [d.name, d.alias, d.slug, d.soc, d.cores, d.hw, d.wifi_label, d.upstream_status_label,
      d.upstream_note, d.owned_note, d.owned ? '已实机 我的实机 owned' : '未持有 未实机验证'].join(' ').toLowerCase();
  }

  function deviceRow(d, m) {
    var cls = d.owned ? ' class="row-primary"' : '';
    var cat = CAT_LABEL[d.category] || d.category;
    var col1 = '<div class="dev-name">' + esc(d.name) +
      (d.owned ? ' <span class="badge b-ok">★ 我的实机</span>' : '') + '</div>' +
      (d.alias ? '<div class="muted small">' + esc(d.alias) + '</div>' : '') +
      '<div class="meta-line"><code class="mono">' + esc(d.slug) + '</code>' +
      '<span class="badge b-tag">' + esc(cat) + '</span>' +
      (d.wifi_label ? '<span class="badge b-tag">' + esc(d.wifi_label) + '</span>' : '') + '</div>' +
      (d.owned && d.owned_note ? '<div class="muted small" style="margin-top:.25rem">我的实机档案：' + esc(d.owned_note) + '</div>' : '');

    var col2 = '<div class="meta-line">' +
      '<span class="badge ' + (SOC_CLS[d.soc] || 'b-tag') + '">' + esc(d.soc) + (d.cores ? ' · ' + esc(d.cores) : '') + '</span>' +
      '<span class="badge ' + (UP_CLS[d.upstream_status] || 'b-tag') + '">' + (UP_ICON[d.upstream_status] || '') + ' 上游' + esc(d.upstream_status_label || d.upstream_status) + '</span></div>' +
      '<div class="meta-line">' + (d.owned
        ? '<span class="badge b-ok">✓ 已实机（持有）</span>'
        : '<span class="badge b-muted">未持有 · 未实机验证</span>') + '</div>' +
      (d.hw ? '<div class="muted small" style="margin-top:.25rem">' + esc(d.hw) + '</div>' : '') +
      (d.upstream_note ? '<div class="muted small">' + esc(d.upstream_note) + '</div>' : '');

    var col3;
    if (d.built && d.build) {
      var b = d.build;
      col3 = '<div class="dl-group">';
      if (b.sysupgrade) {
        col3 += '<a class="btn btn-dl btn-sm" href="' + esc(b.sysupgrade.url) + '" target="_blank" rel="noopener" download>⬇ sysupgrade.bin · ' + esc(b.sysupgrade.size_human) + '</a>';
      }
      if (b.initramfs) {
        col3 += '<a class="btn btn-dl btn-sm" href="' + esc(b.initramfs.url) + '" target="_blank" rel="noopener" download>⬇ initramfs · ' + esc(b.initramfs.size_human) + '</a>';
      }
      col3 += '</div><div class="meta-line"><span class="muted small">来自 <a href="' + esc(b.release_url) + '" target="_blank" rel="noopener">' + esc(b.tag) + '</a></span>';
      if (!b.sysupgrade) col3 += ' <span class="badge b-warn">该 Release 只含内存引导包</span>';
      if (b.soc_mismatch) col3 += ' <span class="badge b-warn">注意：资产前缀 ' + esc(b.soc_in_asset) + ' 与注册表 SoC ' + esc(d.soc) + ' 不一致</span>';
      col3 += '</div>';
    } else {
      col3 = '<span class="muted small">当前最新 Release 未包含此机型产物（可能仅输出内存引导包或本次构建未完成）</span>';
    }

    var col4 = '<div><a href="' + esc(d.doc_url) + '" target="_blank" rel="noopener">' + esc(d.doc_title || '上游刷机文档') + ' ↗</a></div>';
    if (d.upstream_artifacts) col4 += '<div class="muted small">上游产物：' + esc(d.upstream_artifacts) + '</div>';
    if (d.built && d.build && d.build.upstream_sha) {
      col4 += '<div class="muted small">上游提交 <a href="https://github.com/' + esc(m.upstream_repo) + '/commit/' + esc(d.build.upstream_sha) + '" target="_blank" rel="noopener"><code>' + esc(d.build.upstream_sha) + '</code></a></div>';
    }

    return '<tr' + cls + '><td>' + col1 + '</td><td>' + col2 + '</td><td>' + col3 + '</td><td>' + col4 + '</td></tr>';
  }

  function renderDevices(data) {
    var m = data.meta;
    var st = m.stats || {};
    var host = $('#deviceFilters');
    host.innerHTML = '';
    FILTERS.forEach(function (f) {
      var n = data.devices.filter(f.fn).length;
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'btn btn-sm' + (state.filter === f.id ? ' active' : '');
      b.textContent = f.label + ' (' + n + ')';
      b.addEventListener('click', function () { state.filter = f.id; renderDevices(CURRENT); });
      host.appendChild(b);
    });

    var devs = data.devices.slice().sort(function (a, b) { return (b.owned ? 1 : 0) - (a.owned ? 1 : 0); });
    var active = FILTERS.filter(function (f) { return f.id === state.filter; })[0] || FILTERS[0];
    var q = state.q.trim().toLowerCase();
    var rows = devs.filter(function (d) {
      if (!active.fn(d)) return false;
      if (q && deviceHaystack(d).indexOf(q) === -1) return false;
      return true;
    });
    $('#deviceTbody').innerHTML = rows.map(function (d) { return deviceRow(d, m); }).join('');
    $('#deviceCount').textContent = '显示 ' + rows.length + ' / ' + data.devices.length + ' 款机型';
    $('#deviceEmpty').classList.toggle('hidden', rows.length > 0);
    $('#deviceSummary').textContent = '共 ' + (st.total_devices || 0) + ' 款 ZWRT 支持机型 · 我的实机 ' + (st.owned_devices || 0) + ' 款（已实机）· 本仓库已编译 ' + (st.built_devices || 0) + ' 款';
  }

  /* ---------------- 校验与元数据卡 ---------------- */
  function renderShared(data) {
    var m = data.meta;
    var host = $('#sharedCards');
    var items = data.shared_assets || [];
    $('#sharedSummary').textContent = '来自最新 Release ' + m.latest_tag + ' · 共 ' + items.length + ' 个共享附件';
    if (!items.length) { host.innerHTML = '<p class="muted">该 Release 没有共享附件。</p>'; return; }
    host.innerHTML = items.map(function (a) {
      var info = SHARED_INFO[a.kind] || SHARED_INFO.other;
      return '<div class="card">' +
        '<div class="card-title">' + esc(info.label) + ' · <span class="mono-name">' + esc(a.name) + '</span></div>' +
        '<div class="card-val"><a class="btn btn-dl btn-sm" href="' + esc(a.url) + '" target="_blank" rel="noopener" download>⬇ 下载 · ' + esc(a.size_human) + '</a>' +
        '<button type="button" class="btn btn-sm copy-btn" data-url="' + esc(a.url) + '">复制链接</button></div>' +
        '<div class="card-sub">' + info.hint + '</div></div>';
    }).join('');
  }

  /* ---------------- 指南 · 我的实机文档 ---------------- */
  function renderGuides(data) {
    var host = $('#ownedDocs');
    if (!host) return;
    var owned = data.devices.filter(function (d) { return d.owned; });
    host.innerHTML = owned.map(function (d) {
      return '<a class="btn btn-sm" href="' + esc(d.doc_url) + '" target="_blank" rel="noopener">' + esc(d.name) + ' · ' + esc(d.doc_title || '刷机文档') + ' ↗</a>';
    }).join('');
  }

  function initTabs() {
    $$('#guideTabs .btn').forEach(function (b) {
      b.addEventListener('click', function () {
        $$('#guideTabs .btn').forEach(function (x) { x.classList.remove('active'); });
        b.classList.add('active');
        $$('.tab-panel').forEach(function (p) { p.classList.remove('active'); });
        var t = $('#' + b.getAttribute('data-tab'));
        if (t) t.classList.add('active');
      });
    });
  }

  /* ---------------- Release 历史 ---------------- */
  function renderReleases(data) {
    var m = data.meta;
    var rels = data.recent_releases || [];
    $('#relSummary').textContent = '最近 ' + rels.length + ' 个 · 按发布时间倒序（共 ' + ((m.stats || {}).releases_count || rels.length) + ' 个 Release）';
    $('#relTbody').innerHTML = rels.map(function (r) {
      var isLatest = r.tag === m.latest_tag;
      return '<tr' + (isLatest ? ' class="row-primary"' : '') + '>' +
        '<td><a href="' + esc(r.url) + '" target="_blank" rel="noopener"><code>' + esc(r.tag) + '</code></a>' +
        (isLatest ? ' <span class="badge b-ok">最新</span>' : '') +
        (r.prerelease ? ' <span class="badge b-warn">预发布</span>' : '') + '</td>' +
        '<td>' + (r.upstream_sha
          ? '<a href="https://github.com/' + esc(m.upstream_repo) + '/commit/' + esc(r.upstream_sha) + '" target="_blank" rel="noopener"><code>' + esc(r.upstream_sha) + '</code></a>'
          : '—') + '</td>' +
        '<td>' + esc(fmtTagDate(r.tag_date)) + '</td>' +
        '<td>' + r.asset_count + ' 个 <span class="muted small">(sysupgrade ' + r.sysupgrade_count + ' · initramfs ' + r.initramfs_count + ')</span></td>' +
        '<td>' + r.built_count + ' 款</td>' +
        '<td>' + esc(fmtTime(r.published_at)) + '</td>' +
        '<td>' + (r.sha256sums_url
          ? '<a href="' + esc(r.sha256sums_url) + '" target="_blank" rel="noopener">sha256sums</a>'
          : '—') + '</td></tr>';
    }).join('');
  }

  /* ---------------- 全量文件浏览器 ---------------- */
  function renderAssets(data) {
    var assets = data.latest_release_assets || [];
    var q = state.assetQ.trim().toLowerCase();
    var shown = assets.filter(function (a) { return !q || String(a.name).toLowerCase().indexOf(q) !== -1; });
    $('#assetSummary').textContent = '最新 Release ' + data.meta.latest_tag + ' · 共 ' + assets.length + ' 个附件';
    $('#assetCount').textContent = '显示 ' + shown.length + ' / ' + assets.length + ' 个文件';
    var html = '';
    ASSET_GROUPS.forEach(function (g) {
      var list = shown.filter(function (a) { return a.group === g.id; });
      if (!list.length) return;
      html += '<div class="grp-title"><span class="badge b-tag">' + list.length + '</span>' + esc(g.title) + '</div>';
      html += '<div class="table-wrap"><table><thead><tr><th>文件名</th><th>大小</th><th>操作</th></tr></thead><tbody>';
      list.forEach(function (a) {
        html += '<tr><td><span class="mono-name">' + esc(a.name) + '</span>' +
          (a.slug ? '<br><span class="muted small">' + esc(a.soc) + ' · ' + esc(a.slug) + '</span>' : '') + '</td>' +
          '<td style="white-space:nowrap">' + esc(a.size_human) + '</td>' +
          '<td><div class="dl-group"><a class="btn btn-dl btn-sm" href="' + esc(a.url) + '" target="_blank" rel="noopener" download>⬇ 下载</a>' +
          '<button type="button" class="btn btn-sm copy-btn" data-url="' + esc(a.url) + '">复制链接</button></div></td></tr>';
      });
      html += '</tbody></table></div>';
    });
    if (!html) html = '<p class="muted">没有匹配的文件。</p>';
    $('#assetGroups').innerHTML = html;
  }

  /* ---------------- 页脚 ---------------- */
  function renderFooter(data) {
    var m = data.meta;
    $('#siteFooter').innerHTML =
      '<p>数据生成于 ' + esc(fmtTime(m.generated_at)) + '（北京时间）· 由 <a href="' + esc(m.pages_workflow_url) + '" target="_blank" rel="noopener">GitHub Actions（pages.yaml）</a> 自动构建并部署到 GitHub Pages · ' +
      '数据源：<a href="' + esc(m.builder_releases_url) + '" target="_blank" rel="noopener">GitHub Releases</a> · 统一机型配置 <a href="' + esc(m.devices_file_url) + '" target="_blank" rel="noopener">configs/device_models_config.json</a></p>' +
      '<p>上游固件：<a href="' + esc(m.upstream_url) + '" target="_blank" rel="noopener">' + esc(m.upstream_repo) + '</a>（' + esc(m.upstream_branch) + ' 分支）· ' +
      '上游刷机文档：<a href="' + esc(m.upstream_flashing_doc) + '" target="_blank" rel="noopener">docs/flashing/README.md</a> · ' +
      '姊妹站：<a href="' + esc(m.sibling_site) + '" target="_blank" rel="noopener">U-Boot 引导中心</a>（<a href="' + esc(m.sibling_repo_url) + '" target="_blank" rel="noopener">' + esc(m.sibling_repo) + '</a>）</p>' +
      '<p>页面风格致谢 <a href="https://github.com/Nattsu39/ZWRT-builder" target="_blank" rel="noopener">Nattsu39/ZWRT-builder</a> 与 <a href="https://github.com/Nattsu39/ZWRT-uboot-builder" target="_blank" rel="noopener">Nattsu39/ZWRT-uboot-builder</a> · 本页为自用二次开发，固件与刷机风险请自行评估。</p>';
  }

  /* ---------------- 复制链接（事件委托） ---------------- */
  document.addEventListener('click', function (ev) {
    var t = ev.target && ev.target.closest ? ev.target.closest('.copy-btn') : null;
    if (!t) return;
    var url = t.getAttribute('data-url') || '';
    var done = function () {
      var old = t.textContent;
      t.textContent = '已复制 ✓';
      setTimeout(function () { t.textContent = old; }, 1400);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(done, function () { window.prompt('复制链接：', url); });
    } else {
      window.prompt('复制链接：', url);
    }
  });

  function render(data) {
    CURRENT = data;
    renderHeader(data);
    renderCards(data);
    renderDevices(data);
    renderShared(data);
    renderGuides(data);
    renderReleases(data);
    renderAssets(data);
    renderFooter(data);
  }

  function boot() {
    initTheme();
    initTabs();
    var search = $('#deviceSearch');
    if (search) search.addEventListener('input', function () {
      state.q = search.value || '';
      if (CURRENT) renderDevices(CURRENT);
    });
    var asearch = $('#assetSearch');
    if (asearch) asearch.addEventListener('input', function () {
      state.assetQ = asearch.value || '';
      if (CURRENT) renderAssets(CURRENT);
    });

    if (DATA) { render(DATA); return; }
    fetch('releases.json', { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(render).catch(function (e) {
      var box = $('#loadError');
      box.classList.remove('hidden');
      box.innerHTML = '<strong>数据加载失败：</strong>' + esc(e && e.message ? e.message : e) + '。请确认 releases.json 与 index.html 在同目录，或直接前往 GitHub Releases 下载。';
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
"""
