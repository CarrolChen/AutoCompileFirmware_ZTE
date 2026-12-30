# SPDX-License-Identifier: GPL-2.0
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (Beta V5.18).
# OpenWrt's package metadata scan parses this include when evaluating the
# overridden speedtestcli Makefile (before make defconfig completes). Install
# the Linux 7.3 compatibility patches into the frozen open-app-filter
# feed package at that point, so its default Build/Prepare applies it cleanly.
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
