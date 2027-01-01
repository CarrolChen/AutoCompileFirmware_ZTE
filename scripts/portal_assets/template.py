"""门户页面模板装配：把 CSS / HTML 骨架 / JS 与内嵌数据合成单文件 index.html。"""
from __future__ import annotations

import json
from typing import Any

from .body import BODY_HTML
from .css import CSS
from .js import JS

INDEX_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ZWRT 固件云编译中心 · 固件下载门户</title>
  <meta name="description" content="CarrolChen 的 ZWRT 固件云编译下载门户：基于 fxfall/ZWRT@master 的 GitHub Actions 云编译产物，展示已持有实机与未持有、未实机验证机型的双清单、我的实机固件下载、共享附件、校验清单、刷机指南与 Release 历史。">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📦</text></svg>">
  <link rel="preconnect" href="https://miaoda.feishu.cn">
  <link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Sans+SC:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
  <style>__CSS__</style>
</head>
<body>
__BODY__
<script>window.INITIAL_DATA = __INITIAL_DATA__;</script>
<script>__JS__</script>
</body>
</html>
"""


def render_index_html(payload: dict[str, Any]) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return (
        INDEX_TEMPLATE
        .replace("__CSS__", CSS)
        .replace("__BODY__", BODY_HTML)
        .replace("__INITIAL_DATA__", data_json)
        .replace("__JS__", JS)
    )
