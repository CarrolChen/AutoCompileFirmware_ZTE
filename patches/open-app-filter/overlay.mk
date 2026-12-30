# SPDX-License-Identifier: GPL-2.0
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (Beta V5.19).
# OpenWrt's package metadata scan parses this include when evaluating the
# overridden speedtestcli Makefile (before make defconfig completes). Install
# the Linux 7.3 compatibility patches into the frozen open-app-filter and
# ovpn-dco feed packages at that point, so their default Build/Prepare applies
# them cleanly.
OPEN_APP_FILTER_PATCH_REPO := $(TOPDIR)/../patches/open-app-filter
OPEN_APP_FILTER_PATCH_001 := $(OPEN_APP_FILTER_PATCH_REPO)/001-kernel-7.3-strncpy-compat.patch
OPEN_APP_FILTER_PATCH_002 := $(OPEN_APP_FILTER_PATCH_REPO)/002-kernel-7.3-netfilter-priority.patch
OPEN_APP_FILTER_PATCH_DIR := $(TOPDIR)/feeds/packages/net/open-app-filter/patches
ifeq ($(wildcard $(OPEN_APP_FILTER_PATCH_001)),)
$(error 缺少 open-app-filter 兼容补丁 $(OPEN_APP_FILTER_PATCH_001))
endif
ifeq ($(wildcard $(OPEN_APP_FILTER_PATCH_002)),)
$(error 缺少 open-app-filter 兼容补丁 $(OPEN_APP_FILTER_PATCH_002))
endif
$(shell if [ -d "$(TOPDIR)/feeds/packages/net/open-app-filter" ]; then mkdir -p "$(OPEN_APP_FILTER_PATCH_DIR)" && install -m 0644 "$(OPEN_APP_FILTER_PATCH_001)" "$(OPEN_APP_FILTER_PATCH_DIR)/001-kernel-7.3-strncpy-compat.patch" && install -m 0644 "$(OPEN_APP_FILTER_PATCH_002)" "$(OPEN_APP_FILTER_PATCH_DIR)/002-kernel-7.3-netfilter-priority.patch"; fi)
OVPN_DCO_PATCH_REPO := $(TOPDIR)/../patches/ovpn-dco
OVPN_DCO_PATCH_002 := $(OVPN_DCO_PATCH_REPO)/002-module-version-fallback.patch
OVPN_DCO_PATCH_DIR := $(TOPDIR)/feeds/packages/kernel/ovpn-dco/patches
ifeq ($(wildcard $(OVPN_DCO_PATCH_002)),)
$(error 缺少 ovpn-dco 兼容补丁 $(OVPN_DCO_PATCH_002))
endif
$(shell if [ -d "$(TOPDIR)/feeds/packages/kernel/ovpn-dco" ]; then mkdir -p "$(OVPN_DCO_PATCH_DIR)" && install -m 0644 "$(OVPN_DCO_PATCH_002)" "$(OVPN_DCO_PATCH_DIR)/002-module-version-fallback.patch"; fi)
