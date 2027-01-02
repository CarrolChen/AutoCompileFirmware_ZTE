#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZWRT 固件云编译第 2 阶段进度监控包装器。

用法（在 zwrt 源码目录执行）：
    python3 "$GITHUB_WORKSPACE/.github/scripts/build_progress.py" \
        --jobs "$(nproc)" --root "$PWD" \
        prepare target/compile package/compile package/install target/install

特性：
  * 依次执行给定的 make 目标（每个目标一次 make -j<N>），原样转发 make 输出；
  * 每 --interval 秒向日志追加一行总进度条，包含：百分比、阶段、已用时间、
    预计剩余时间、当前正在编译的条目（构建工具/工具链/内核/软件包及路径）、
    已完成/总包数；
  * 阶段按预期耗时加权（prepare → target/compile → package/compile
    → package/install → target/install），包进度通过 .config 启用包数与 OpenWrt
    staging_dir/target-*/stamp/.*_installed 产物数实时估算，作为时间进度的
    提前量校正（最多领先 25 个百分点，避免包统计口径偏差导致虚高）；
  * 任一阶段失败时输出失败标记与当时的进度，并以相同退出码退出。
"""
from __future__ import annotations

import argparse
import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

# 每个阶段的预期耗时（秒），用于分配进度权重与估算 ETA。
PHASES = {
    "prepare": ("准备工具链与元数据 (prepare)", 600.0),
    "target/compile": ("交叉工具链与目标内核 (target/compile)", 3600.0),
    "package/compile": ("软件包与全量 kmods (package/compile)", 7200.0),
    "package/install": ("安装根文件系统 (package/install)", 900.0),
    "target/install": ("安装目标产物与 ImageBuilder 封装 (target/install)", 600.0),
}
DEFAULT_PHASE = ("其他构建阶段", 600.0)

PKG_CONFIG_RE = re.compile(r"^CONFIG_PACKAGE_([A-Za-z0-9_.+\-]+)=[ym]\s*$")
STAMP_RE = re.compile(r"^\.(.+?)_(?:installed|built)$")
COMPILE_LINE_RE = re.compile(r"-C\s+(\S*(?:package|feeds)/\S+)\s+compile\b")
CURRENT_PATH_RE = re.compile(
    r"(?:^|\s)-C\s+['\"]?(\S*(?:tools|toolchain|target|package|feeds)/\S+)"
)
ERROR_PKG_RE = re.compile(r"ERROR:\s+(package/\S+)\s+failed to build", re.IGNORECASE)

CURRENT_KIND_BY_TOP = {
    "tools": "构建工具",
    "toolchain": "工具链",
    "target": "内核/镜像",
    "package": "软件包",
    "feeds": "软件包",
}

BAR_WIDTH = 20


def fmt_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def progress_bar(percent: float, width: int = BAR_WIDTH) -> str:
    percent = min(100.0, max(0.0, percent))
    filled = int(round(width * percent / 100.0))
    return "█" * filled + "░" * (width - filled)


def enabled_packages(root: Path) -> set[str]:
    names: set[str] = set()
    cfg = root / ".config"
    if not cfg.is_file():
        return names
    try:
        for line in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = PKG_CONFIG_RE.match(line.strip())
            if m:
                names.add(m.group(1))
    except OSError:
        pass
    return names


def installed_packages(root: Path, enabled: set[str]) -> set[str]:
    """扫描 OpenWrt 目标包安装/构建 stamp，返回已完成的启用包名集合。"""
    found: set[str] = set()
    stamp_root = root / "staging_dir"
    if stamp_root.is_dir():
        for stamp_file in stamp_root.glob("target-*/stamp/.*"):
            name = stamp_file.name[1:]
            m = STAMP_RE.match(stamp_file.name)
            if m:
                name = m.group(1)
            if name in enabled:
                found.add(name)
    build_root = root / "build_dir"
    if build_root.is_dir():
        for built in build_root.glob("target-*/*/.built"):
            name = built.parent.name
            if name in enabled:
                found.add(name)
    return found


class LineReader(threading.Thread):
    """后台读取子进程输出，保证主线程可定时输出心跳进度。"""

    def __init__(self, stream, out_queue: "queue.Queue[str | None]") -> None:
        super().__init__(daemon=True)
        self.stream = stream
        self.out_queue = out_queue

    def run(self) -> None:
        try:
            for line in iter(self.stream.readline, ""):
                self.out_queue.put(line)
        finally:
            try:
                self.stream.close()
            except OSError:
                pass
            self.out_queue.put(None)


class ProgressReporter:
    def __init__(
        self,
        root: Path,
        targets: list[str],
        jobs: int,
        interval: float,
        start_time: float,
    ) -> None:
        self.root = root
        self.targets = targets
        self.jobs = jobs
        self.interval = max(5.0, interval)
        self.start_time = start_time
        self.enabled = enabled_packages(root)
        self.baseline = installed_packages(root, self.enabled)
        self.total_pkgs = max(len(self.enabled - self.baseline), 1)
        self.weights = []
        for target in targets:
            label, expected = PHASES.get(target, DEFAULT_PHASE)
            self.weights.append((target, label, expected))
        self.total_expected = sum(w[2] for w in self.weights) or 1.0
        self.seen_compile: set[str] = set()
        self.current_path = ""
        self.last_error_pkg = ""

    def elapsed(self) -> float:
        return time.monotonic() - self.start_time

    def completed_packages(self) -> int:
        stamps = installed_packages(self.root, self.enabled) - self.baseline
        # 某些包可能不写 stamp（或路径不同），以已在日志中出现的 compile 单元兜底。
        return max(len(stamps), len(self.seen_compile))

    def normalize_path(self, raw: str) -> str:
        path = raw.strip().strip("'\"").replace("\\", "/")
        root_text = str(self.root).replace("\\", "/")
        if path.startswith(root_text + "/"):
            path = path[len(root_text) + 1 :]
        while path.startswith("./"):
            path = path[2:]
        return path.rstrip("/")

    def describe_current(self, target: str) -> str:
        if not self.current_path:
            return f"{target}（阶段启动中）"
        path = self.current_path
        top = path.split("/", 1)[0]
        kind = CURRENT_KIND_BY_TOP.get(top, "构建项")
        return f"{kind} {path}"

    def observe_line(self, line: str) -> None:
        m = COMPILE_LINE_RE.search(line)
        if m:
            pkg = self.normalize_path(m.group(1))
            self.seen_compile.add(pkg)
            self.current_path = pkg
            return
        m = CURRENT_PATH_RE.search(line)
        if m:
            self.current_path = self.normalize_path(m.group(1))
        m = ERROR_PKG_RE.search(line)
        if m:
            self.last_error_pkg = m.group(1)

    def overall_percent(
        self, phase_index: int, phase_start: float, now: float
    ) -> float:
        done_weight = sum(
            self.weights[i][2] for i in range(phase_index)
        )
        target = self.weights[phase_index][0]
        label, expected = self.weights[phase_index][1], self.weights[phase_index][2]
        phase_elapsed = max(0.0, now - phase_start)
        time_frac = min(phase_elapsed / expected, 0.99)
        frac = time_frac
        if target == "package/compile":
            pkg_frac = min(self.completed_packages() / self.total_pkgs, 0.99)
            # 以时间进度为主，包进度最多领先 25 个百分点，避免统计口径偏差导致虚高。
            frac = max(time_frac, min(pkg_frac, time_frac + 0.25, 0.99))
        total = self.total_expected
        return min(99.9, 100.0 * (done_weight + frac * expected) / total)

    def progress_line(
        self,
        phase_index: int,
        phase_start: float,
        now: float,
        finished: bool = False,
        failed: bool = False,
    ) -> str:
        total_elapsed = now - self.start_time
        if finished:
            percent = 100.0
        else:
            percent = self.overall_percent(phase_index, phase_start, now)
        label = self.weights[phase_index][1]
        target = self.weights[phase_index][0]

        if percent >= 3.0 and not finished:
            eta = total_elapsed * (100.0 - percent) / percent
        else:
            eta = max(self.total_expected - total_elapsed, 0.0)

        parts = [
            f"[编译进度] {progress_bar(percent)} {percent:5.1f}%",
            f"阶段 {phase_index + 1}/{len(self.weights)} {label}",
            f"已用 {fmt_duration(total_elapsed)}",
            f"预计剩余 {fmt_duration(eta)}" if not finished else "已完成",
        ]

        if not finished:
            parts.append(f"当前编译: {self.describe_current(target)}")
        if target == "package/compile" or self.seen_compile:
            done = self.completed_packages()
            total = max(self.total_pkgs, done)
            parts.append(f"已编译 {done}/{total} 包")
        if failed:
            where = self.last_error_pkg or self.current_path
            parts.append(f"失败于 {where or target}")

        return " | ".join(parts)

    def emit(self, line: str) -> None:
        print(line, flush=True)


def run_command(
    cmd: list[str], root: Path
) -> tuple[subprocess.Popen, "queue.Queue[str | None]"]:
    proc = subprocess.Popen(
        cmd,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        bufsize=1,
    )
    out_queue: "queue.Queue[str | None]" = queue.Queue()
    reader = LineReader(proc.stdout, out_queue)
    reader.start()
    return proc, out_queue


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ZWRT 第 2 阶段编译进度条包装器（原样转发 make 输出）"
    )
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--root", default=".", help="OpenWrt 源码根目录（含 .config）")
    parser.add_argument("--interval", type=float, default=5.0, help="进度心跳间隔（秒）")
    parser.add_argument("--make", dest="make_bin", default="make", help="make 可执行文件")
    parser.add_argument("targets", nargs="+", help="依次执行的 make 目标")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    start_time = time.monotonic()
    reporter = ProgressReporter(root, args.targets, args.jobs, args.interval, start_time)

    reporter.emit(
        "===== ZWRT 编译进度监控已启动（每 %.0f 秒刷新一次） ====="
        % reporter.interval
    )
    reporter.emit(
        f"[编译进度] 目标包总数（.config 启用）≈ {len(reporter.enabled)}，"
        f"构建命令：{args.make_bin} -j{args.jobs} {' / '.join(args.targets)}"
    )

    for idx, target in enumerate(args.targets):
        phase_start = time.monotonic()
        reporter.current_path = ""
        reporter.last_error_pkg = ""
        label = reporter.weights[idx][1]
        reporter.emit(
            f"\n[编译进度] 阶段 {idx + 1}/{len(args.targets)} 开始：{label} "
            f"（{args.make_bin} -j{args.jobs} {target}）"
        )
        reporter.emit(reporter.progress_line(idx, phase_start, time.monotonic()))

        cmd = [args.make_bin, f"-j{args.jobs}", target]
        proc, out_queue = run_command(cmd, root)
        last_beat = time.monotonic()

        while True:
            try:
                item = out_queue.get(timeout=0.5)
            except queue.Empty:
                item = "\0"  # 仅表示超时，无输出行
            if item is None:
                break
            if item != "\0":
                reporter.observe_line(item)
                sys.stdout.write(item)
                sys.stdout.flush()

            now = time.monotonic()
            if now - last_beat >= reporter.interval:
                reporter.emit(reporter.progress_line(idx, phase_start, now))
                last_beat = now

        return_code = proc.wait()
        now = time.monotonic()
        if return_code != 0:
            reporter.emit(
                "::error::"
                + reporter.progress_line(
                    idx, phase_start, now, failed=True
                )
            )
            reporter.emit(
                f"[编译进度] 构建失败：阶段 {idx + 1}/{len(args.targets)} {label} "
                f"退出码 {return_code}，总耗时 {fmt_duration(now - start_time)}"
            )
            return return_code

        # 阶段完成，打印一行阶段完成提示
        reporter.emit(
            f"[编译进度] 阶段 {idx + 1}/{len(args.targets)} 完成：{label}，"
            f"阶段耗时 {fmt_duration(now - phase_start)}，"
            f"总耗时 {fmt_duration(now - start_time)}"
        )

    now = time.monotonic()
    reporter.emit(
        "[编译进度] {} 100.0% | 全部构建阶段完成 | 总耗时 {}".format(
            progress_bar(100.0), fmt_duration(now - start_time)
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
