"""页面样式（浅色 / 深色主题变量、卡片、徽章、按钮、表格）。"""

CSS = r"""
    :root {
      --bg: #ffffff;
      --bg-alt: #f6f8fa;
      --bg-card: #f6f8fa;
      --bg-row-hl: #f0fbf3;
      --border: #d0d7de;
      --border-soft: #eaeef2;
      --text: #1f2328;
      --muted: #57606a;
      --accent: #0969da;
      --accent-hover: #0550ae;
      --dl-bg: #eef6ff;
      --dl-bd: #b6d7ff;
      --dl-fg: #0550ae;
      --dl-hover: #dceeff;
      --ok-bg: #dafbe1;
      --ok-fg: #1a7f37;
      --warn-bg: #fff8c5;
      --warn-fg: #9a6700;
      --warn-bd: #d4a72c;
      --info-bg: #ddf4ff;
      --info-fg: #0969da;
      --purple-bg: #fbefff;
      --purple-fg: #8250df;
      --tag-bg: #eff1f3;
      --tag-fg: #424a53;
      --mark-bg: #fff0a8;
      --shadow: 0 1px 2px rgba(31, 35, 40, 0.04);
    }
    [data-theme="dark"] {
      --bg: #0d1117;
      --bg-alt: #161b22;
      --bg-card: #161b22;
      --bg-row-hl: rgba(46, 160, 67, 0.10);
      --border: #30363d;
      --border-soft: #21262d;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #58a6ff;
      --accent-hover: #79c0ff;
      --dl-bg: rgba(56, 139, 253, 0.15);
      --dl-bd: rgba(56, 139, 253, 0.4);
      --dl-fg: #79c0ff;
      --dl-hover: rgba(56, 139, 253, 0.25);
      --ok-bg: rgba(46, 160, 67, 0.2);
      --ok-fg: #3fb950;
      --warn-bg: rgba(187, 128, 9, 0.18);
      --warn-fg: #e3b341;
      --warn-bd: rgba(187, 128, 9, 0.45);
      --info-bg: rgba(56, 139, 253, 0.18);
      --info-fg: #79c0ff;
      --purple-bg: rgba(163, 113, 247, 0.18);
      --purple-fg: #d2a8ff;
      --tag-bg: #21262d;
      --tag-fg: #c9d1d9;
      --mark-bg: rgba(210, 153, 34, 0.35);
      --shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
    }
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
      max-width: 1180px;
      margin: 0 auto;
      /* 顶部留出一条空带给右上角的主题切换悬浮按钮 */
      padding: 3.2rem 1rem 3rem;
      color: var(--text);
      background: var(--bg);
      line-height: 1.55;
      transition: background-color .15s ease, color .15s ease;
    }
    /* 右上角固定的浅色 / 深色切换按钮（点击自主切换） */
    .theme-fab {
      position: fixed;
      top: .85rem;
      right: 1rem;
      z-index: 9999;
      display: inline-flex;
      align-items: center;
      gap: .3rem;
      padding: .42rem .85rem;
      border: 1px solid var(--border);
      border-radius: 999px;
      background: var(--bg-card);
      color: var(--text);
      font-size: .84rem;
      font-weight: 600;
      font-family: inherit;
      line-height: 1.2;
      cursor: pointer;
      box-shadow: 0 2px 10px rgba(31, 35, 40, 0.14), 0 0 0 1px var(--border-soft);
      transition: background-color .15s ease, border-color .15s ease, transform .12s ease, box-shadow .15s ease;
    }
    .theme-fab:hover {
      background: var(--bg-alt);
      border-color: var(--accent);
      transform: translateY(-1px);
      box-shadow: 0 4px 14px rgba(31, 35, 40, 0.2);
    }
    .theme-fab:active { transform: translateY(0); }
    .theme-fab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    [data-theme="dark"] .theme-fab { box-shadow: 0 2px 12px rgba(0, 0, 0, 0.5), 0 0 0 1px var(--border); }
    header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      flex-wrap: wrap;
      gap: .85rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: .9rem;
    }
    h1 {
      margin: 0;
      font-size: 1.65rem;
      letter-spacing: -.01em;
      display: flex;
      align-items: center;
      gap: .5rem;
      flex-wrap: wrap;
    }
    h2 {
      margin: 2.1rem 0 .75rem;
      font-size: 1.22rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: .4rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: .5rem;
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    code, pre, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
    code {
      background: var(--bg-alt);
      padding: .12rem .36rem;
      border-radius: 5px;
      font-size: .86em;
      border: 1px solid var(--border-soft);
    }
    pre {
      background: var(--bg-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: .9rem 1rem;
      overflow-x: auto;
      font-size: .86rem;
      margin: .5rem 0;
      line-height: 1.5;
    }
    .muted { color: var(--muted); font-size: .88rem; }
    .small { font-size: .8rem; }
    .notice {
      background: var(--warn-bg);
      border: 1px solid var(--warn-bd);
      border-radius: 8px;
      padding: .85rem 1rem;
      margin: 1rem 0;
      font-size: .92rem;
    }
    .notice strong { color: var(--warn-fg); }
    .info-box {
      background: var(--info-bg);
      border: 1px solid var(--dl-bd);
      border-radius: 8px;
      padding: .75rem 1rem;
      margin: .75rem 0;
      font-size: .9rem;
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: .85rem;
      margin: 1rem 0;
    }
    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: .9rem 1rem;
      box-shadow: var(--shadow);
    }
    .card-title {
      font-size: .78rem;
      letter-spacing: .02em;
      color: var(--muted);
      margin-bottom: .4rem;
      font-weight: 600;
    }
    .card-val {
      font-size: 1rem;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: .45rem;
      flex-wrap: wrap;
    }
    .card-sub {
      font-size: .82rem;
      color: var(--muted);
      margin-top: .4rem;
      word-break: break-word;
      line-height: 1.55;
    }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: .25rem;
      padding: .1rem .48rem;
      border-radius: 999px;
      font-size: .74rem;
      font-weight: 600;
      vertical-align: middle;
      white-space: nowrap;
    }
    .b-ok { background: var(--ok-bg); color: var(--ok-fg); }
    .b-warn { background: var(--warn-bg); color: var(--warn-fg); }
    .b-info { background: var(--info-bg); color: var(--info-fg); }
    .b-purple { background: var(--purple-bg); color: var(--purple-fg); }
    .b-tag { background: var(--tag-bg); color: var(--tag-fg); }
    .b-muted { background: var(--tag-bg); color: var(--muted); font-weight: 500; }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: .45rem;
      align-items: center;
      margin: .75rem 0;
    }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: .3rem;
      padding: .36rem .72rem;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: var(--bg);
      color: var(--text);
      font-size: .84rem;
      cursor: pointer;
      font-weight: 500;
      transition: background-color .12s ease, border-color .12s ease;
    }
    .btn:hover { background: var(--bg-alt); text-decoration: none; }
    .btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
    .btn-sm { padding: .2rem .52rem; font-size: .78rem; }
    .btn-dl { background: var(--dl-bg); border-color: var(--dl-bd); color: var(--dl-fg); font-weight: 600; }
    .btn-dl:hover { background: var(--dl-hover); }
    input[type="search"] {
      padding: .42rem .75rem;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: .88rem;
      min-width: 240px;
      flex: 1 1 260px;
      max-width: 460px;
      background: var(--bg);
      color: var(--text);
    }
    input[type="search"]:focus {
      outline: 2px solid var(--accent);
      outline-offset: -1px;
    }
    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--bg);
      box-shadow: var(--shadow);
    }
    table { width: 100%; border-collapse: collapse; font-size: .89rem; }
    th, td {
      padding: .62rem .75rem;
      border-bottom: 1px solid var(--border-soft);
      text-align: left;
      vertical-align: top;
    }
    th { background: var(--bg-alt); font-weight: 600; white-space: nowrap; font-size: .84rem; }
    tr:last-child td { border-bottom: none; }
    tr.row-primary { background: var(--bg-row-hl); }
    .dl-group { display: flex; flex-wrap: wrap; gap: .38rem; align-items: center; }
    .meta-line { margin-top: .28rem; display: flex; flex-wrap: wrap; gap: .35rem; align-items: center; }
    .dev-name { font-weight: 650; }
    .mono-name { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: .82rem; word-break: break-all; }
    .grp-title {
      margin: 1.05rem 0 .45rem;
      font-size: .95rem;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: .5rem;
      flex-wrap: wrap;
    }
    .tabs { display: flex; gap: .4rem; flex-wrap: wrap; margin-bottom: .6rem; }
    .tab-panel { display: none; }
    .tab-panel.active { display: block; }
    .guide-box {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: .95rem 1.1rem;
      background: var(--bg);
      box-shadow: var(--shadow);
    }
    .guide-box h4 { margin: .9rem 0 .3rem; font-size: .95rem; }
    .guide-box h4:first-child { margin-top: 0; }
    .guide-box ol, .guide-box ul { margin: .35rem 0 .55rem 1.25rem; padding: 0; }
    .guide-box li { margin: .3rem 0; }
    .chips { display: flex; flex-wrap: wrap; gap: .35rem; margin: .5rem 0; }
    .callout {
      border-left: 4px solid var(--warn-bd);
      background: var(--warn-bg);
      border-radius: 6px;
      padding: .6rem .85rem;
      margin: .6rem 0;
      font-size: .88rem;
    }
    .callout strong { color: var(--warn-fg); }
    footer {
      margin-top: 2.6rem;
      border-top: 1px solid var(--border);
      padding-top: .9rem;
      color: var(--muted);
      font-size: .84rem;
      line-height: 1.7;
    }
    .hidden { display: none !important; }
    @media (max-width: 720px) {
      body { padding: 3rem .6rem 2.5rem; }
      .theme-fab { top: .6rem; right: .6rem; padding: .34rem .7rem; font-size: .8rem; }
      h1 { font-size: 1.35rem; }
      th, td { padding: .5rem .55rem; }
    }
"""
