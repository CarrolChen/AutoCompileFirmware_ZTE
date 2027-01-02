#!/usr/bin/env python3
from pathlib import Path
import re

def pkgs(name):
    return [p for p in Path("feeds").rglob(name) if p.is_dir() and (p / "Makefile").is_file()]

removed = []
for p in pkgs("luci-app-autoshell"):
    f = p / "init.d/autoreboot"
    if f.exists():
        f.unlink()
        removed.append(str(f))
for p in pkgs("luci-app-mac"):
    f = p / "root/etc/config/autoreboot"
    if f.exists():
        f.unlink()
        removed.append(str(f))
    c = p / "luasrc/controller/brukamen_mac.lua"
    if c.exists():
        s = c.read_text(errors="replace")
        t = re.sub(r'^\s*entry\(\{"admin", "services", "autoreboot"\}.*?\r?\n', '', s, flags=re.M)
        if t != s:
            c.write_text(t)
            removed.append(f"legacy menu in {c}")
for p in pkgs("luci-app-design-config"):
    f = p / "root/etc/config/design"
    if f.exists():
        f.unlink()
        removed.append(str(f))
    m = p / "Makefile"
    if m.exists():
        s = m.read_text(errors="replace")
        t = re.sub(r'\ndefine Package/(?:\$\(PKG_NAME\)|luci-app-design-config)/conffiles\n\s*/etc/config/design\nendef\n', '\n', s)
        if t != s:
            m.write_text(t)
            removed.append(f"conffiles in {m}")
checks = {
    "luci-app-autoshell": ["init.d/autoreboot"],
    "luci-app-mac": ["root/etc/config/autoreboot"],
    "luci-app-design-config": ["root/etc/config/design"],
}
bad = [str(p / r) for n, rs in checks.items() for p in pkgs(n) for r in rs if (p / r).exists()]
if bad:
    raise SystemExit("冲突文件仍存在: " + ", ".join(bad))
print("已修复外部 LuCI 包文件冲突: " + ("; ".join(removed) if removed else "无需修改"))
