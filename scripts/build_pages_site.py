#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZWRT 固件云编译中心 · GitHub Pages 站点生成器（纯标准库，无第三方依赖）

用法（GitHub Actions 中由 .github/workflows/pages.yaml 调用）：
    python scripts/build_pages_site.py --site-dir ./site

数据来源：
  * configs/device_models_config.json —— 统一机型配置（34 款：编译字段 owned/wifi/downlink_optical/voice + 上游适配与门户展示元数据）
  * GitHub Releases API   —— CarrolChen/AutoCompileFirmware_ZTE 的发布记录与附件
  * GitHub Commits API    —— fxfall/ZWRT@<branch> 最新提交（用于「上游是否有新提交」实时比对）

依赖：scripts/portal_assets/（css.py / body.py / js.py / template.py，纯静态字符串）

产物（写入 --site-dir）：
  * index.html     单文件门户（数据内嵌于 window.INITIAL_DATA，也可 fetch releases.json 刷新）
  * releases.json  同一份 payload 的纯 JSON
  * .nojekyll      关闭 GitHub Pages 的 Jekyll 处理

命名适配器（Release tag / 资产文件名）全部集中在文件顶部常量与 parse_release() 里。
后续若要调整 Release 命名格式，只改这几条正则即可，页面与数据层不受影响：
  * tag 形如   zwrt-<YYYYMMDD>-<上游短SHA>                —— TAG_RE（保持不变）
  * 固件资产   carrolchen-<target>-<slug>-<kind>          —— ASSET_RE
               （2026-12-26 起新构建用 carrolchen- 前缀；历史 Release 的 zwrt- 前缀同样兼容）
  * Release 正文  「- Source: `fxfall/ZWRT@master` (`<sha>`)」 —— SOURCE_RE / CONFIG_RE

本地离线模拟（不访问 GitHub，用真实抓下来的 API JSON）：
    python scripts/build_pages_site.py \
        --devices  ./configs/device_models_config.json \
        --releases-json  ./sample-releases.json \
        --upstream-commit-json ./sample-upstream-commit.json \
        --site-dir ./site
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# --------------------------------------------------------------------------
# 常量 / 命名适配器
# --------------------------------------------------------------------------
DEFAULT_BUILDER_REPO = "CarrolChen/AutoCompileFirmware_ZTE"
DEFAULT_UPSTREAM_REPO = "fxfall/ZWRT"
DEFAULT_UPSTREAM_BRANCH = "master"
DEFAULT_SIBLING_REPO = "CarrolChen/AutoCompileUboot_ZTE"
DEFAULT_DEVICES_FILE = "configs/device_models_config.json"
DEFAULT_SITE_URL = "https://carrolchen.github.io/AutoCompileFirmware_ZTE/"

# Release tag：zwrt-20261225-f12059a（保持不变）
TAG_RE = re.compile(r"^zwrt-(?P<date>\d{8})-(?P<sha>[0-9a-fA-F]{7,40})$")
# 固件资产（新前缀 carrolchen-；历史 Release 的 zwrt- 前缀仍兼容）：
#   carrolchen-zte-zx279133-star_sg350h-squashfs-sysupgrade.bin / -initramfs.itb
#   carrolchen-zte-zx279132-zte_g7615-... / carrolchen-zx279128-zte_zxhn-z500-initramfs.uImage
#   zwrt-zte-zx279133-star_sg350h-...（旧）
ASSET_RE = re.compile(
    r"^(?:zwrt|carrolchen)-(?P<target>zte-zx\d+|zx279128)-(?P<slug>.+?)-"
    r"(?P<kind>squashfs-sysupgrade\.bin|initramfs\.itb|initramfs\.uImage)$"
)
KIND_MAP = {
    "squashfs-sysupgrade.bin": "sysupgrade",
    "initramfs.itb": "initramfs",
    "initramfs.uImage": "initramfs",
}
# Release 正文：- Source: `fxfall/ZWRT@master` (`f12059a`)
SOURCE_RE = re.compile(r"fxfall/ZWRT@(?P<branch>[A-Za-z0-9._\-/]+)`?\s*\(`?(?P<sha>[0-9a-fA-F]{7,40})")
CONFIG_RE = re.compile(r"Config:\s*`?(?P<cfg>[^\s`]+)")

SHARED_KINDS = ("sha256", "manifest", "profiles", "buildinfo", "rootfs", "kmods", "plugins", "other")


def human_size(num: int | float | None) -> str:
    """按十进制（1000 进制）格式化文件大小，与 GitHub 页面显示口径一致。"""
    if num is None:
        return "—"
    try:
        n = float(num)
    except (TypeError, ValueError):
        return "—"
    if n <= 0:
        return "—"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while n >= 1000 and i < len(units) - 1:
        n /= 1000.0
        i += 1
    return f"{int(n)} B" if i == 0 else f"{n:.1f} {units[i]}"


def classify_shared(name: str) -> str:
    """把非按机型命名的 Release 附件归类。"""
    low = (name or "").lower()
    if low.startswith("sha256sums"):
        return "sha256"
    if low.endswith(".manifest"):
        return "manifest"
    if low == "profiles.json":
        return "profiles"
    if low.endswith(".buildinfo"):
        return "buildinfo"
    if low.startswith("rootfs.") or "-rootfs." in low:
        return "rootfs"
    if "kmods" in low:
        return "kmods"
    if "plugins" in low:
        return "plugins"
    if low.endswith(".tar.zst"):
        return "kmods"
    return "other"


# --------------------------------------------------------------------------
# GitHub API
# --------------------------------------------------------------------------
def github_get_json(url: str, token: str | None = None, timeout: int = 25, retries: int = 2) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "zwrt-pages-builder",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # noqa: PERF203
            last_err = RuntimeError(f"HTTP {e.code} for {url}: {e.reason}")
            if e.code in (403, 429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(2 + attempt * 3)
                continue
            break
        except Exception as e:  # urllib.error.URLError / timeout / json
            last_err = e
            if attempt < retries:
                time.sleep(2 + attempt * 3)
                continue
            break
    raise RuntimeError(f"GitHub API 请求失败：{url}（{last_err}）")


def normalize_upstream_commit(c: dict[str, Any]) -> dict[str, Any]:
    commit = c.get("commit") or {}
    sha = c.get("sha") or ""
    msg = commit.get("message") or ""
    return {
        "ok": True,
        "sha": sha,
        "short": sha[:7],
        "message": msg.splitlines()[0][:160] if msg else "",
        "date": ((commit.get("committer") or {}).get("date") or (commit.get("author") or {}).get("date") or ""),
        "url": c.get("html_url") or (f"https://github.com/{DEFAULT_UPSTREAM_REPO}/commit/{sha}" if sha else ""),
    }


def fetch_remote_upstream(upstream_repo: str, branch: str, token: str | None) -> dict[str, Any]:
    try:
        c = github_get_json(f"https://api.github.com/repos/{upstream_repo}/commits/{branch}", token)
        return normalize_upstream_commit(c)
    except Exception as e:  # 非致命：页面上显示“暂时无法实时检查”
        return {"ok": False, "error": str(e)[:240]}


# --------------------------------------------------------------------------
# 数据整形
# --------------------------------------------------------------------------
def parse_release(raw: dict[str, Any], repo: str) -> dict[str, Any]:
    """把单个 GitHub Release 规范化；所有命名解析都走这里。"""
    tag = (raw.get("tag_name") or "").strip()
    m = TAG_RE.match(tag)
    body = raw.get("body") or ""
    ms = SOURCE_RE.search(body)
    mc = CONFIG_RE.search(body)

    assets: list[dict[str, Any]] = []
    for a in raw.get("assets") or []:
        name = a.get("name") or ""
        size = int(a.get("size") or 0)
        rec: dict[str, Any] = {
            "name": name,
            "size": size,
            "size_human": human_size(size),
            "url": a.get("browser_download_url") or f"https://github.com/{repo}/releases/download/{tag}/{name}",
            "updated_at": a.get("updated_at") or "",
        }
        ma = ASSET_RE.match(name)
        if ma:
            rec["kind"] = KIND_MAP[ma.group("kind")]
            rec["slug"] = ma.group("slug")
            target = ma.group("target")
            rec["soc"] = target.split("-", 1)[1] if "-" in target else target
            rec["target"] = ma.group("target")
        else:
            rec["kind"] = classify_shared(name)
            rec["slug"] = None
            rec["soc"] = None
        assets.append(rec)

    return {
        "tag": tag,
        "name": raw.get("name") or tag,
        "url": raw.get("html_url") or f"https://github.com/{repo}/releases/tag/{tag}",
        "published_at": raw.get("published_at") or raw.get("created_at") or "",
        "created_at": raw.get("created_at") or "",
        "prerelease": bool(raw.get("prerelease")),
        "draft": bool(raw.get("draft")),
        "tag_date": m.group("date") if m else "",
        "tag_sha": m.group("sha") if m else "",
        "upstream_branch": ms.group("branch") if ms else "",
        "upstream_sha": ms.group("sha") if ms else (m.group("sha") if m else ""),
        "upstream_sha_source": "release-body" if ms else ("tag" if m else ""),
        "config_file": mc.group("cfg") if mc else "",
        "assets": assets,
        "asset_count": len(assets),
    }


def build_payload(
    devices_doc: dict[str, Any],
    raw_releases: list[dict[str, Any]],
    remote_upstream: dict[str, Any],
    opts: argparse.Namespace,
    now_iso: str,
) -> dict[str, Any]:
    raw_registry = list(devices_doc.get("devices") or [])
    if not raw_registry:
        raise SystemExit("configs/device_models_config.json 里没有任何机型（devices 为空）")
    # 统一机型配置：profile 为唯一编译标识；门户展示字段可来自同一份 JSON，也可缺省自动补齐
    registry = []
    for raw_d in raw_registry:
        d = dict(raw_d)
        d["slug"] = d.get("slug") or d.get("profile") or ""
        if not d["slug"]:
            raise SystemExit("机型配置缺少 profile/slug")
        d["soc"] = d.get("soc") or d.get("subtarget") or ""
        if not d.get("name"):
            d["name"] = " ".join(x for x in (d.get("vendor"), d.get("model")) if x) or d["slug"]
        d["owned"] = bool(d.get("owned"))
        d.setdefault("alias", "")
        d.setdefault("cores", "")
        d.setdefault("hw", "")
        d.setdefault("category", "pon-wifi" if d.get("wifi") else "pon-nowifi")
        if not d.get("wifi_label"):
            d["wifi_label"] = "Wi-Fi" if d.get("wifi") else "无 Wi-Fi"
        d.setdefault("upstream_status", "unknown")
        d.setdefault("upstream_status_label", "未知")
        d.setdefault("upstream_note", "")
        d.setdefault("owned_note", "")
        d.setdefault("doc_title", "")
        d.setdefault("doc_path", "docs/flashing/README.md")
        registry.append(d)

    releases = [parse_release(r, opts.builder_repo) for r in raw_releases]
    releases = [r for r in releases if not r["draft"]]
    releases.sort(key=lambda r: (r["published_at"] or "", r["tag"]), reverse=True)
    if not releases:
        raise SystemExit("没有找到任何 Release（或全部为 draft）")
    latest = releases[0]

    dev_by_slug = {d["slug"]: d for d in registry}

    # 资产里出现的 slug 若不在机型注册表里 → 降级为“其他附件”，页面照常展示不丢文件
    for r in releases:
        for a in r["assets"]:
            if a.get("kind") in ("sysupgrade", "initramfs") and a.get("slug") not in dev_by_slug:
                a["unknown_slug"] = a.get("slug")
                a["kind"] = "other"
                a["slug"] = None

    # 每个机型“最新一次带产物的 Release”：按发布时间从新到旧扫描
    build_index: dict[str, dict[str, Any]] = {}
    for r in releases:
        for a in r["assets"]:
            slug = a.get("slug")
            if not slug or a["kind"] not in ("sysupgrade", "initramfs"):
                continue
            b = build_index.setdefault(
                slug,
                {
                    "tag": r["tag"],
                    "release_url": r["url"],
                    "published_at": r["published_at"],
                    "upstream_sha": r["upstream_sha"],
                    "upstream_sha_source": r["upstream_sha_source"],
                    "files": {},
                },
            )
            b["files"].setdefault(
                a["kind"],
                {k: a[k] for k in ("name", "size", "size_human", "url", "soc")},
            )

    # Release 级汇总（历史表用）
    for r in releases:
        slugs_all = sorted({a["slug"] for a in r["assets"] if a.get("slug") and a["kind"] in ("sysupgrade", "initramfs")})
        r["built_devices"] = slugs_all
        r["built_count"] = len(slugs_all)
        r["sysupgrade_count"] = sum(1 for a in r["assets"] if a["kind"] == "sysupgrade")
        r["initramfs_count"] = sum(1 for a in r["assets"] if a["kind"] == "initramfs")
        r["sha256sums_url"] = next((a["url"] for a in r["assets"] if a["kind"] == "sha256"), "")

    # 合并机型注册表 + 构建产物
    merged: list[dict[str, Any]] = []
    for d in registry:
        x = dict(d)
        doc_path = d.get("doc_path") or "docs/flashing/README.md"
        x["doc_url"] = f"https://github.com/{opts.upstream_repo}/blob/{opts.upstream_branch}/{doc_path}"
        b = build_index.get(d["slug"])
        x["built"] = bool(b)
        if b:
            sys_a = b["files"].get("sysupgrade")
            ini_a = b["files"].get("initramfs")
            any_a = sys_a or ini_a
            x["build"] = {
                "tag": b["tag"],
                "release_url": b["release_url"],
                "published_at": b["published_at"],
                "upstream_sha": b["upstream_sha"],
                "upstream_sha_source": b["upstream_sha_source"],
                "sysupgrade": sys_a,
                "initramfs": ini_a,
                "soc_in_asset": any_a["soc"] if any_a else "",
                "soc_mismatch": bool(any_a and d.get("soc") and d["soc"] != any_a["soc"]),
            }
        else:
            x["build"] = None
        merged.append(x)

    # 最新 Release 的附件分组（页面“全量文件浏览器”用）
    def asset_group(kind: str) -> str:
        if kind in ("sysupgrade", "initramfs", "rootfs", "kmods", "plugins", "other"):
            return kind
        return "meta" if kind in ("sha256", "manifest", "profiles", "buildinfo") else "other"

    latest_assets = [
        {
            "name": a["name"],
            "size": a["size"],
            "size_human": a["size_human"],
            "url": a["url"],
            "kind": a["kind"],
            "group": asset_group(a["kind"]),
            "slug": a.get("slug"),
            "soc": a.get("soc"),
        }
        for a in latest["assets"]
    ]
    shared_assets = [a for a in latest_assets if a["kind"] in SHARED_KINDS]

    recent_releases = [
        {
            "tag": r["tag"],
            "name": r["name"],
            "url": r["url"],
            "published_at": r["published_at"],
            "tag_date": r["tag_date"],
            "upstream_sha": r["upstream_sha"],
            "upstream_branch": r["upstream_branch"] or opts.upstream_branch,
            "upstream_sha_source": r["upstream_sha_source"],
            "asset_count": r["asset_count"],
            "sysupgrade_count": r["sysupgrade_count"],
            "initramfs_count": r["initramfs_count"],
            "built_count": r["built_count"],
            "built_devices": r["built_devices"],
            "sha256sums_url": r["sha256sums_url"],
            "prerelease": r["prerelease"],
        }
        for r in releases[: max(1, opts.max_releases)]
    ]

    status_counts = Counter(d.get("upstream_status") or "unknown" for d in merged)
    stats = {
        "total_devices": len(merged),
        "owned_devices": sum(1 for d in merged if d.get("owned")),
        "built_devices": sum(1 for d in merged if d["built"]),
        "built_owned_devices": sum(1 for d in merged if d["built"] and d.get("owned")),
        "upstream_status_counts": dict(status_counts),
        "releases_count": len(releases),
        "latest_assets_count": latest["asset_count"],
    }

    repo = opts.builder_repo
    meta = {
        "title": "ZWRT 固件云编译中心",
        "subtitle": "CarrolChen 的自用固件下载门户",
        "maintainer": devices_doc.get("maintainer") or "CarrolChen",
        "builder_repo": repo,
        "builder_url": f"https://github.com/{repo}",
        "builder_releases_url": f"https://github.com/{repo}/releases",
        "builder_actions_url": f"https://github.com/{repo}/actions",
        "build_workflow_url": f"https://github.com/{repo}/actions/workflows/build.yaml",
        "sync_workflow_url": f"https://github.com/{repo}/actions/workflows/sync.yaml",
        "firmware_workflow_url": f"https://github.com/{repo}/actions/workflows/firmware.yaml",
        "pages_workflow_url": f"https://github.com/{repo}/actions/workflows/pages.yaml",
        "config_file_url": f"https://github.com/{repo}/tree/main/configs",
        "config_files": [
            "configs/my_shared.config",
            "configs/device_models_config.json",
        ],
        "devices_file_url": f"https://github.com/{repo}/blob/main/configs/device_models_config.json",
        "upstream_repo": opts.upstream_repo,
        "upstream_branch": opts.upstream_branch,
        "upstream_url": f"https://github.com/{opts.upstream_repo}",
        "upstream_commits_url": f"https://github.com/{opts.upstream_repo}/commits/{opts.upstream_branch}",
        "upstream_flashing_doc": f"https://github.com/{opts.upstream_repo}/blob/{opts.upstream_branch}/docs/flashing/README.md",
        "sibling_repo": opts.sibling_repo,
        "sibling_repo_url": f"https://github.com/{opts.sibling_repo}",
        "sibling_site": "https://carrolchen.github.io/AutoCompileUboot_ZTE/",
        "site_url": opts.site_url,
        "generated_at": now_iso,
        "latest_tag": latest["tag"],
        "latest_release_url": latest["url"],
        "latest_published_at": latest["published_at"],
        "latest_tag_date": latest["tag_date"],
        "latest_tag_sha": latest["tag_sha"],
        "upstream_sha": latest["upstream_sha"],
        "upstream_sha_short": (latest["upstream_sha"] or "")[:7],
        "upstream_sha_source": latest["upstream_sha_source"],
        "upstream_branch_recorded": latest["upstream_branch"] or opts.upstream_branch,
        "config_file": "configs/my_shared.config（统一共用配置）+ configs/device_models_config.json（按 wifi 字段过滤封装）",
        "remote_upstream": remote_upstream,
        "stats": stats,
        "owned_title": devices_doc.get("owned_title") or "我的实机 · 已持有",
        "unowned_title": devices_doc.get("unowned_title") or "未持有 · 未实机验证",
        "devices_source": devices_doc.get("source") or "",
    }

    return {
        "meta": meta,
        "devices": merged,
        "shared_assets": shared_assets,
        "recent_releases": recent_releases,
        "latest_release_assets": latest_assets,
        "generated_at": now_iso,
    }


# --------------------------------------------------------------------------
# 页面模板（CSS / HTML 骨架 / JS 拆到 scripts/portal_assets/）
# --------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parent))
from portal_assets.template import render_index_html  # noqa: E402


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ZWRT 固件云编译中心 · GitHub Pages 站点生成器", formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--site-dir", default="site", help="输出目录（默认 ./site）")
    p.add_argument("--devices", default=DEFAULT_DEVICES_FILE, help="统一机型配置 JSON（默认 configs/device_models_config.json）")
    p.add_argument("--builder-repo", default=DEFAULT_BUILDER_REPO, help="固件云编译仓库 owner/repo")
    p.add_argument("--upstream-repo", default=DEFAULT_UPSTREAM_REPO, help="上游固件仓库 owner/repo")
    p.add_argument("--upstream-branch", default=DEFAULT_UPSTREAM_BRANCH, help="上游分支名")
    p.add_argument("--sibling-repo", default=DEFAULT_SIBLING_REPO, help="姊妹仓库（U-Boot 站）owner/repo")
    p.add_argument("--site-url", default=DEFAULT_SITE_URL, help="站点地址")
    p.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or None, help="GitHub Token（默认取 GITHUB_TOKEN 环境变量）")
    p.add_argument("--releases-json", default=None, help="离线模拟：直接读取本地 Releases API JSON，不请求 GitHub")
    p.add_argument("--upstream-commit-json", default=None, help="离线模拟：读取本地 fxfall/ZWRT@branch commit API JSON")
    p.add_argument("--skip-remote-upstream", action="store_true", help="跳过上游最新提交的实时查询")
    p.add_argument("--max-releases", type=int, default=20, help="Release 历史最多展示条数（默认 20）")
    p.add_argument("--generated-at", default=None, help="覆盖生成时间（ISO 8601，测试用）")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    dev_path = Path(args.devices)
    if not dev_path.exists():
        raise SystemExit(f"机型注册表不存在：{dev_path}")
    devices_doc = json.loads(dev_path.read_text(encoding="utf-8"))
    if isinstance(devices_doc, list):
        devices_doc = {"devices": devices_doc}

    if args.releases_json:
        raw = json.loads(Path(args.releases_json).read_text(encoding="utf-8"))
    else:
        raw = github_get_json(f"https://api.github.com/repos/{args.builder_repo}/releases?per_page={max(args.max_releases, 30)}", args.token)
    if isinstance(raw, dict) and "releases" in raw:
        raw = raw["releases"]
    if not isinstance(raw, list):
        raise SystemExit("Releases API 返回格式不是数组")

    if args.skip_remote_upstream:
        remote = {"ok": False, "error": "本地模拟时跳过了实时检查（--skip-remote-upstream）"}
    elif args.upstream_commit_json:
        remote = normalize_upstream_commit(json.loads(Path(args.upstream_commit_json).read_text(encoding="utf-8")))
    else:
        remote = fetch_remote_upstream(args.upstream_repo, args.upstream_branch, args.token)

    now_iso = args.generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    payload = build_payload(devices_doc, raw, remote, args, now_iso)

    site = Path(args.site_dir)
    site.mkdir(parents=True, exist_ok=True)
    html = render_index_html(payload)
    (site / "index.html").write_text(html, encoding="utf-8")
    (site / "releases.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (site / ".nojekyll").write_text("", encoding="utf-8")

    m = payload["meta"]
    st = m["stats"]
    ru = m["remote_upstream"]
    rel_state = "n/a"
    if ru.get("ok") and ru.get("sha"):
        same = str(ru["sha"]).lower().startswith(str(m["upstream_sha"]).lower())
        rel_state = f"{'same as' if same else 'ahead of'} built {m['upstream_sha']} (remote {ru.get('short')})"
    print(f"[zwrt-portal] releases={st['releases_count']} latest={m['latest_tag']} published={m['latest_published_at']}")
    print(f"[zwrt-portal] upstream={m['upstream_sha']} (from {m['upstream_sha_source']}) remote: {rel_state}")
    print(f"[zwrt-portal] devices={st['total_devices']} owned={st['owned_devices']} built={st['built_devices']} latest_assets={st['latest_assets_count']}")
    print(f"[zwrt-portal] wrote {site / 'index.html'} ({(site / 'index.html').stat().st_size} bytes), {site / 'releases.json'} ({(site / 'releases.json').stat().st_size} bytes), {site / '.nojekyll'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
