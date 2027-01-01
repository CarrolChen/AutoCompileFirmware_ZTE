"""页面样式（双清单机型表 + 状态卡 / 共享附件 / 指南 / Release 历史 / 文件浏览器，浅深色主题）。"""

CSS = r"""
  :root {
    --bg: #f3f6fb;
    --bg-alt: #eef2f8;
    --card: #ffffff;
    --text: #172033;
    --muted: #65708a;
    --line: #e3e8f2;
    --brand: #1f5eff;
    --brand-soft: #eaf0ff;
    --cyan: #0ea5b7;
    --chip133-bg: #e0edff;
    --chip133-text: #0b4fd6;
    --chip133-border: #93b9ff;
    --chip132-bg: #ffedd5;
    --chip132-text: #c2410c;
    --chip132-border: #fdba74;
    --chip128-bg: #ccfbf1;
    --chip128-text: #0f766e;
    --chip128-border: #5eead4;
    --cap-wifi-bg: #e0f2fe;
    --cap-wifi-text: #0369a1;
    --cap-wifi-border: #7dd3fc;
    --cap-fttr-bg: #f3e8ff;
    --cap-fttr-text: #7e22ce;
    --cap-fttr-border: #d8b4fe;
    --cap-voice-bg: #dcfce7;
    --cap-voice-text: #15803d;
    --cap-voice-border: #86efac;
    --ok: #0f9d76;
    --ok-soft: #e6f7f1;
    --ok-bg: var(--ok-soft);
    --ok-fg: var(--ok);
    --warn-soft: #fff7e6;
    --warn: #b7791f;
    --warn-bg: var(--warn-soft);
    --warn-fg: var(--warn);
    --warn-bd: #f2d49b;
    --info-bg: #e8f3ff;
    --info-fg: #0b5bd3;
    --purple-bg: #f3e8ff;
    --purple-fg: #7e22ce;
    --tag-bg: #eef2f8;
    --tag-fg: #4b5874;
    --dl-bg: #eef6ff;
    --dl-bd: #b6d7ff;
    --dl-fg: #0550ae;
    --dl-hover: #dceeff;
    --mark-bg: #fff0a8;
    --shadow: 0 14px 40px rgba(18, 38, 86, 0.08);
    --radius: 16px;
  }
  [data-theme="dark"] {
    --bg: #0c1120;
    --bg-alt: #11192b;
    --card: #131a2c;
    --text: #e9eefc;
    --muted: #96a3c2;
    --line: #23304f;
    --brand: #6b96ff;
    --brand-soft: rgba(107, 150, 255, 0.14);
    --cyan: #35c7d8;
    --chip133-bg: rgba(59, 130, 246, 0.24);
    --chip133-text: #c3d9ff;
    --chip133-border: rgba(147, 197, 253, 0.58);
    --chip132-bg: rgba(249, 115, 22, 0.24);
    --chip132-text: #ffd0a6;
    --chip132-border: rgba(253, 186, 116, 0.58);
    --chip128-bg: rgba(20, 184, 166, 0.24);
    --chip128-text: #99f6e4;
    --chip128-border: rgba(94, 234, 212, 0.58);
    --cap-wifi-bg: rgba(56, 189, 248, 0.20);
    --cap-wifi-text: #a5e0ff;
    --cap-wifi-border: rgba(125, 211, 252, 0.52);
    --cap-fttr-bg: rgba(192, 132, 252, 0.20);
    --cap-fttr-text: #e6ccff;
    --cap-fttr-border: rgba(216, 180, 254, 0.52);
    --cap-voice-bg: rgba(34, 197, 94, 0.20);
    --cap-voice-text: #b9f6ca;
    --cap-voice-border: rgba(134, 239, 172, 0.52);
    --ok: #3ed8aa;
    --ok-soft: rgba(62, 216, 170, 0.12);
    --ok-bg: var(--ok-soft);
    --ok-fg: var(--ok);
    --warn-soft: rgba(245, 180, 60, 0.12);
    --warn: #f3c45b;
    --warn-bg: var(--warn-soft);
    --warn-fg: var(--warn);
    --warn-bd: rgba(245, 180, 60, 0.32);
    --info-bg: rgba(56, 139, 253, 0.18);
    --info-fg: #79c0ff;
    --purple-bg: rgba(163, 113, 247, 0.20);
    --purple-fg: #d2a8ff;
    --tag-bg: rgba(100, 116, 150, 0.18);
    --tag-fg: #c9d1d9;
    --dl-bg: rgba(56, 139, 253, 0.16);
    --dl-bd: rgba(56, 139, 253, 0.42);
    --dl-fg: #79c0ff;
    --dl-hover: rgba(56, 139, 253, 0.26);
    --mark-bg: rgba(210, 153, 34, 0.35);
    --shadow: 0 16px 50px rgba(0, 0, 0, 0.35);
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    font-family: "Noto Sans SC", -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background:
      radial-gradient(1000px 500px at 85% -10%, rgba(37, 99, 235, 0.12), transparent 60%),
      radial-gradient(800px 420px at 0% 0%, rgba(14, 165, 183, 0.10), transparent 55%),
      var(--bg);
    color: var(--text);
    line-height: 1.6;
    min-height: 100vh;
  }
  a { color: var(--brand); text-decoration: none; }
  a:hover { text-decoration: underline; }
  code, pre, .mono, .mono-name { font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
  code { background: var(--bg-alt); padding: .12rem .36rem; border-radius: 5px; font-size: .86em; border: 1px solid var(--line); }
  pre { background: var(--bg-alt); border: 1px solid var(--line); border-radius: 10px; padding: .9rem 1rem; overflow-x: auto; font-size: .84rem; margin: .5rem 0; line-height: 1.55; }
  .wrap { width: 100%; max-width: none; margin: 0 auto; padding: 18px 18px 48px; }
  header {
    display: flex; justify-content: space-between; align-items: flex-start; gap: 20px;
    padding: 26px 28px; margin-bottom: 22px;
    background: linear-gradient(135deg, rgba(31, 94, 255, 0.10), rgba(14, 165, 183, 0.08));
    border: 1px solid var(--line); border-radius: 22px; box-shadow: var(--shadow);
    position: relative; overflow: hidden;
  }
  header::after {
    content: ""; position: absolute; width: 260px; height: 260px; right: -70px; top: -110px;
    background: radial-gradient(circle, rgba(31,94,255,.18), transparent 65%); pointer-events: none;
  }
  .hero-main { position: relative; z-index: 1; min-width: 0; }
  .hero-title { margin: 0 0 8px; font-size: clamp(24px, 3vw, 34px); letter-spacing: .3px; }
  .hero-sub { margin: 0; color: var(--muted); font-size: 14px; max-width: 1100px; }
  .badges { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
  .badge {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px; border-radius: 999px;
    font-size: 12px; font-weight: 600; border: 1px solid var(--line); background: var(--card);
    vertical-align: middle; white-space: nowrap;
  }
  .badge.blue, .b-info { color: var(--brand); border-color: rgba(31,94,255,.25); background: var(--brand-soft); }
  .badge.green, .b-ok { color: var(--ok); border-color: rgba(15,157,118,.25); background: var(--ok-soft); }
  .badge.amber, .b-warn { color: var(--warn); border-color: rgba(183,121,31,.25); background: var(--warn-soft); }
  .b-purple { color: var(--purple-fg); border-color: rgba(126,34,206,.22); background: var(--purple-bg); }
  .b-tag { color: var(--tag-fg); border-color: var(--line); background: var(--tag-bg); font-weight: 500; }
  .b-muted { color: var(--muted); border-color: var(--line); background: var(--tag-bg); font-weight: 500; }
  .toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; position: relative; z-index: 1; }
  .header-toolbar { justify-content: flex-end; max-width: none; }
  .btn {
    display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 10px;
    border: 1px solid var(--line); background: var(--card); color: var(--text); font-size: 13px;
    font-weight: 500; cursor: pointer; transition: .18s ease; text-decoration: none;
  }
  .btn:hover { transform: translateY(-1px); border-color: var(--brand); color: var(--brand); text-decoration: none; }
  .btn.primary, .btn.active { background: var(--brand); border-color: var(--brand); color: #fff; }
  .btn.primary:hover { opacity: .92; color: #fff; }
  .btn.small-btn, .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
  .btn.small-btn:disabled { opacity: .45; cursor: not-allowed; transform: none; border-color: var(--line); color: var(--muted); }
  .btn-dl { background: var(--dl-bg); border-color: var(--dl-bd); color: var(--dl-fg); font-weight: 600; }
  .btn-dl:hover { background: var(--dl-hover); border-color: var(--brand); color: var(--brand); }
  section { margin-top: 26px; }
  .section-head { display: flex; justify-content: space-between; align-items: end; gap: 16px; flex-wrap: wrap; margin-bottom: 14px; }
  .section-head h2 { margin: 0; font-size: 20px; border: 0; padding: 0; display: block; }
  .section-head p { margin: 3px 0 0; color: var(--muted); font-size: 13px; }
  h2 { margin: 2.1rem 0 .75rem; font-size: 20px; border-bottom: 1px solid var(--line); padding-bottom: .4rem; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .5rem; }
  .notice {
    display: flex; gap: 10px; align-items: flex-start; padding: 12px 15px; border-radius: 12px;
    background: var(--brand-soft); border: 1px solid rgba(31,94,255,.18); color: var(--text);
    font-size: 13px; margin-bottom: 14px;
  }
  .notice strong { color: var(--brand); }
  #topNotice, #loadError { display: block; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; margin: 1rem 0; }
  .card {
    background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
    padding: 16px 17px; box-shadow: 0 4px 16px rgba(18, 38, 86, 0.04);
  }
  .card .label { color: var(--muted); font-size: 12px; }
  .card .value { margin-top: 6px; font-size: 20px; font-weight: 700; letter-spacing: .2px; }
  .card .hint { margin-top: 4px; color: var(--muted); font-size: 12px; }
  .card-title { font-size: 12px; color: var(--muted); margin-bottom: 6px; font-weight: 600; }
  .card-val { font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .card-sub { font-size: 12px; color: var(--muted); margin-top: 6px; word-break: break-word; line-height: 1.6; }
  .toolbar-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
  .toolbar-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  input[type="search"] {
    padding: .46rem .78rem; border: 1px solid var(--line); border-radius: 10px; font-size: .88rem;
    min-width: 240px; flex: 1 1 260px; max-width: none; background: var(--card); color: var(--text);
  }
  input[type="search"]:focus { outline: 2px solid var(--brand); outline-offset: -1px; }
  .table-wrap {
    background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
    box-shadow: var(--shadow); overflow-x: auto;
  }
  table { width: 100%; border-collapse: collapse; min-width: 0; font-size: 13px; }
  #deviceTable, #unownedTable { width: 100%; min-width: 0; table-layout: fixed; }
  #deviceTable th:nth-child(1), #unownedTable th:nth-child(1) { width: 8.5%; }
  #deviceTable th:nth-child(2), #unownedTable th:nth-child(2) { width: 26%; }
  #deviceTable th:nth-child(3), #unownedTable th:nth-child(3) { width: 18%; }
  #deviceTable th:nth-child(4), #unownedTable th:nth-child(4) { width: 13%; }
  #deviceTable th:nth-child(5), #unownedTable th:nth-child(5) { width: 6.5%; }
  #deviceTable th:nth-child(6), #unownedTable th:nth-child(6) { width: 9%; }
  #deviceTable th:nth-child(7), #unownedTable th:nth-child(7) { width: 19%; }
  thead th {
    text-align: left; font-size: 12px; font-weight: 600; color: var(--muted);
    background: rgba(100, 116, 150, 0.07); padding: 12px 12px 8px; white-space: normal;
    border-bottom: 1px solid var(--line); vertical-align: top;
  }
  thead tr.filter-row th { padding: 6px 8px 11px; background: rgba(100, 116, 150, 0.035); border-bottom: 1px solid var(--line); }
  .field-filter {
    width: 100%; min-width: 0; height: 30px; padding: 0 6px; border-radius: 8px; border: 1px solid var(--line);
    background: var(--card); color: var(--text); font-family: inherit; font-size: 12px; cursor: pointer; outline: none; transition: .15s ease;
  }
  .field-filter:hover { border-color: var(--brand); }
  .field-filter:focus { border-color: var(--brand); box-shadow: 0 0 0 3px rgba(31, 94, 255, 0.12); }
  .field-filter.active { border-color: var(--brand); background: var(--brand-soft); color: var(--brand); font-weight: 600; }
  tbody td { padding: 12px 12px; border-bottom: 1px solid var(--line); font-size: 13px; vertical-align: middle; word-break: break-word; }
  tbody tr:last-child td { border-bottom: 0; }
  tbody tr:hover { background: rgba(31, 94, 255, 0.035); }
  tr.row-primary { background: rgba(230, 247, 241, 0.45); }
  .mono-name { font-size: 12px; word-break: break-all; }
  .model { font-weight: 700; font-size: 13.5px; white-space: normal; word-break: break-word; }
  .name-cell { min-width: 0; }
  .name-primary { font-weight: 600; white-space: normal; }
  .name-extra { margin-top: 5px; display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
  .name-note { margin-top: 4px; color: var(--muted); font-size: 12px; line-height: 1.5; }
  .profile-chip {
    display: inline-flex; align-items: center; padding: 3px 8px; border-radius: 7px;
    background: var(--brand-soft); color: var(--brand); border: 1px solid rgba(31,94,255,.18);
    font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; white-space: normal; word-break: break-all;
  }
  .subtag {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
    font-size: 12px; font-weight: 700; letter-spacing: .2px; white-space: nowrap;
    font-family: "JetBrains Mono", Consolas, monospace;
  }
  .subtag::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
  .subtag.zx279133 { background: var(--chip133-bg); color: var(--chip133-text); border: 1px solid var(--chip133-border); }
  .subtag.zx279132 { background: var(--chip132-bg); color: var(--chip132-text); border: 1px solid var(--chip132-border); }
  .subtag.zx279128 { background: var(--chip128-bg); color: var(--chip128-text); border: 1px solid var(--chip128-border); }
  .cap-list { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; min-width: 0; }
  .cap-tag {
    display: inline-flex; align-items: center; gap: 4px; padding: 3px 8px; border-radius: 7px;
    font-size: 11.5px; font-weight: 600; white-space: nowrap; border: 1px solid transparent;
  }
  .cap-tag.wifi.yes { background: var(--cap-wifi-bg); color: var(--cap-wifi-text); border-color: var(--cap-wifi-border); }
  .cap-tag.fttr.yes { background: var(--cap-fttr-bg); color: var(--cap-fttr-text); border-color: var(--cap-fttr-border); }
  .cap-tag.voice.yes { background: var(--cap-voice-bg); color: var(--cap-voice-text); border-color: var(--cap-voice-border); }
  .cap-tag.no { background: rgba(100, 116, 150, 0.08); color: var(--muted); border: 1px dashed var(--line); font-weight: 500; }
  .release-link {
    display: inline-flex; align-items: center; gap: 5px; padding: 5px 11px; border-radius: 999px;
    background: var(--ok-soft); border: 1px solid rgba(15, 157, 118, 0.28); color: var(--ok);
    font-weight: 600; font-size: 12.5px; transition: .18s ease;
  }
  .release-link:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(15,157,118,.18); text-decoration: none; }
  .not-yet {
    display: inline-flex; align-items: center; padding: 5px 10px; border-radius: 999px;
    background: rgba(100, 116, 150, 0.10); color: var(--muted); font-size: 12px; border: 1px dashed var(--line);
  }
  .dl-group { display: flex; flex-wrap: wrap; gap: .38rem; align-items: center; }
  .meta-line { margin-top: .28rem; display: flex; flex-wrap: wrap; gap: .35rem; align-items: center; }
  .fw-cell { display: flex; flex-direction: column; gap: 6px; align-items: flex-start; min-width: 0; }
  .fw-cell .btn-dl { white-space: nowrap; }
  .fw-meta { color: var(--muted); font-size: 12px; }
  .fw-warn { color: var(--warn); font-size: 12px; }
  .muted { color: var(--muted); }
  .small { font-size: 12px; }
  .grp-title { margin: 1.05rem 0 .45rem; font-size: 14px; font-weight: 600; display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; }
  .tabs { display: flex; gap: .4rem; flex-wrap: wrap; margin-bottom: .6rem; }
  .tab-panel { display: none; }
  .tab-panel.active { display: block; }
  .guide-box { border: 1px solid var(--line); border-radius: var(--radius); padding: 1rem 1.15rem; background: var(--card); box-shadow: var(--shadow); }
  .guide-box h4 { margin: .95rem 0 .3rem; font-size: 15px; }
  .guide-box h4:first-child { margin-top: 0; }
  .guide-box ol, .guide-box ul { margin: .35rem 0 .55rem 1.25rem; padding: 0; }
  .guide-box li { margin: .3rem 0; }
  .chips { display: flex; flex-wrap: wrap; gap: .35rem; margin: .5rem 0; }
  .callout { border-left: 4px solid var(--warn-bd); background: var(--warn-bg); border-radius: 8px; padding: .65rem .9rem; margin: .6rem 0; font-size: 13px; }
  .callout strong { color: var(--warn-fg); }
  .empty-row td { text-align: center; padding: 30px; color: var(--muted); }
  footer { margin-top: 34px; color: var(--muted); font-size: 12px; line-height: 1.75; border-top: 1px solid var(--line); padding-top: 1rem; text-align: center; }
  .hidden { display: none !important; }
  @media (max-width: 1180px) {
    #deviceTable, #unownedTable { table-layout: auto; min-width: 1080px; }
    .fw-cell .btn-dl { white-space: normal; }
  }
  @media (max-width: 980px) {
    .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    header { flex-direction: column; }
    .header-toolbar { justify-content: flex-start; max-width: none; }
  }
  @media (max-width: 560px) {
    .cards { grid-template-columns: 1fr; }
    .wrap { padding: 14px 10px 40px; }
    header { padding: 20px 18px; }
    .hero-title { font-size: 24px; }
  }
"""
