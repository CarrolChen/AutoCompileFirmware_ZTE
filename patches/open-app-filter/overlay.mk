# SPDX-License-Identifier: GPL-2.0
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (V0.0.0.1).
# OpenWrt's package metadata scan parses this include when evaluating the
# overridden speedtestcli Makefile (before make defconfig completes). Install
# the Linux 7.3 compatibility patches into the frozen open-app-filter,
# ovpn-dco and quectel-qmi-wwan feed packages at that point, so their default
# Build/Prepare applies them cleanly.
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
QUECTEL_QMI_WWAN_PATCH_REPO := $(TOPDIR)/../patches/quectel-qmi-wwan
QUECTEL_QMI_WWAN_PATCH_011 := $(QUECTEL_QMI_WWAN_PATCH_REPO)/011-fix-build-for-kernel-6.12.patch
QUECTEL_QMI_WWAN_PATCH_DIR := $(TOPDIR)/feeds/packages/kernel/quectel-qmi-wwan/patches
ifeq ($(wildcard $(QUECTEL_QMI_WWAN_PATCH_011)),)
$(error 缺少 quectel-qmi-wwan 兼容补丁 $(QUECTEL_QMI_WWAN_PATCH_011))
endif
$(shell if [ -d "$(TOPDIR)/feeds/packages/kernel/quectel-qmi-wwan" ]; then mkdir -p "$(QUECTEL_QMI_WWAN_PATCH_DIR)" && install -m 0644 "$(QUECTEL_QMI_WWAN_PATCH_011)" "$(QUECTEL_QMI_WWAN_PATCH_DIR)/011-fix-build-for-kernel-6.12.patch"; fi)
V4L2LOOPBACK_PATCH_REPO := $(TOPDIR)/../patches/v4l2loopback
V4L2LOOPBACK_PATCH_001 := $(V4L2LOOPBACK_PATCH_REPO)/001-kernel-6.18-v4l2-fh-api.patch
V4L2LOOPBACK_PATCH_DIR := $(TOPDIR)/feeds/packages/kernel/v4l2loopback/patches
ifeq ($(wildcard $(V4L2LOOPBACK_PATCH_001)),)
$(error 缺少 v4l2loopback 兼容补丁 $(V4L2LOOPBACK_PATCH_001))
endif
$(shell if [ -d "$(TOPDIR)/feeds/packages/kernel/v4l2loopback" ]; then mkdir -p "$(V4L2LOOPBACK_PATCH_DIR)" && install -m 0644 "$(V4L2LOOPBACK_PATCH_001)" "$(V4L2LOOPBACK_PATCH_DIR)/001-kernel-6.18-v4l2-fh-api.patch"; fi)
XTABLES_ADDONS_PATCH_REPO := $(TOPDIR)/../patches/xtables-addons
XTABLES_ADDONS_PATCH_600 := $(XTABLES_ADDONS_PATCH_REPO)/600-kernel-7.3-xtables-compat.patch
XTABLES_ADDONS_PATCH_DIR := $(TOPDIR)/feeds/packages/net/xtables-addons/patches
ifeq ($(wildcard $(XTABLES_ADDONS_PATCH_600)),)
$(error 缺少 xtables-addons 兼容补丁 $(XTABLES_ADDONS_PATCH_600))
endif
$(shell if [ -d "$(TOPDIR)/feeds/packages/net/xtables-addons" ]; then mkdir -p "$(XTABLES_ADDONS_PATCH_DIR)" && install -m 0644 "$(XTABLES_ADDONS_PATCH_600)" "$(XTABLES_ADDONS_PATCH_DIR)/600-kernel-7.3-xtables-compat.patch"; fi)
BATMAN_ADV_PKG_MAKEFILE := $(TOPDIR)/../patches/batman-adv/Makefile
BATMAN_ADV_PKG_DIR := $(TOPDIR)/feeds/routing/batman-adv
ifeq ($(wildcard $(BATMAN_ADV_PKG_MAKEFILE)),)
$(error 缺少 batman-adv 兼容 Makefile $(BATMAN_ADV_PKG_MAKEFILE))
endif
$(shell if [ -d "$(BATMAN_ADV_PKG_DIR)" ]; then install -m 0644 "$(BATMAN_ADV_PKG_MAKEFILE)" "$(BATMAN_ADV_PKG_DIR)/Makefile"; fi)
SHORTCUTMENU_PKG_MAKEFILE := $(TOPDIR)/../patches/luci-app-shortcutmenu/Makefile
SHORTCUTMENU_PKG_DIR := $(TOPDIR)/feeds/small/luci-app-shortcutmenu
ifeq ($(wildcard $(SHORTCUTMENU_PKG_MAKEFILE)),)
$(error 缺少 luci-app-shortcutmenu 兼容 Makefile $(SHORTCUTMENU_PKG_MAKEFILE))
endif
$(shell if [ -d "$(SHORTCUTMENU_PKG_DIR)" ]; then install -m 0644 "$(SHORTCUTMENU_PKG_MAKEFILE)" "$(SHORTCUTMENU_PKG_DIR)/Makefile"; fi)

DAHDI_LINUX_PATCH_REPO := $(TOPDIR)/../patches/dahdi-linux
DAHDI_LINUX_PATCH_209 := $(DAHDI_LINUX_PATCH_REPO)/209-kernel-7.3-kbuild-and-timers.patch
DAHDI_LINUX_PATCH_DIR := $(TOPDIR)/feeds/telephony/libs/dahdi-linux/patches
ifeq ($(wildcard $(DAHDI_LINUX_PATCH_209)),)
$(error 缺少 dahdi-linux 兼容补丁 $(DAHDI_LINUX_PATCH_209))
endif
$(shell if [ -d "$(TOPDIR)/feeds/telephony/libs/dahdi-linux" ]; then mkdir -p "$(DAHDI_LINUX_PATCH_DIR)" && install -m 0644 "$(DAHDI_LINUX_PATCH_209)" "$(DAHDI_LINUX_PATCH_DIR)/209-kernel-7.3-kbuild-and-timers.patch"; fi)

R8101_PATCH_REPO := $(TOPDIR)/../patches/r8101
R8101_PATCH_120 := $(R8101_PATCH_REPO)/120-kernel-7.3-compat.patch
R8101_PATCH_DIR := $(TOPDIR)/package/kernel/r8101/patches
ifeq ($(wildcard $(R8101_PATCH_120)),)
$(error 缺少 r8101 兼容补丁 $(R8101_PATCH_120))
endif
$(shell if [ -d "$(TOPDIR)/package/kernel/r8101" ]; then mkdir -p "$(R8101_PATCH_DIR)" && install -m 0644 "$(R8101_PATCH_120)" "$(R8101_PATCH_DIR)/120-kernel-7.3-compat.patch"; fi)

R8152_PATCH_REPO := $(TOPDIR)/../patches/r8152
R8152_PATCH_120 := $(R8152_PATCH_REPO)/120-kernel-7.3-compat.patch
R8152_PATCH_DIR := $(TOPDIR)/package/kernel/r8152/patches
ifeq ($(wildcard $(R8152_PATCH_120)),)
$(error 缺少 r8152 兼容补丁 $(R8152_PATCH_120))
endif
$(shell if [ -d "$(TOPDIR)/package/kernel/r8152" ]; then mkdir -p "$(R8152_PATCH_DIR)" && install -m 0644 "$(R8152_PATCH_120)" "$(R8152_PATCH_DIR)/120-kernel-7.3-compat.patch"; fi)

RTPENGINE_PATCH_REPO := $(TOPDIR)/../patches/rtpengine
RTPENGINE_PATCH_105 := $(RTPENGINE_PATCH_REPO)/105-kernel-7.3-kbuild-ccflags.patch
RTPENGINE_PATCH_DIR := $(TOPDIR)/feeds/telephony/net/rtpengine/patches
ifeq ($(wildcard $(RTPENGINE_PATCH_105)),)
$(error 缺少 rtpengine 兼容补丁 $(RTPENGINE_PATCH_105))
endif
$(shell if [ -d "$(TOPDIR)/feeds/telephony/net/rtpengine" ]; then mkdir -p "$(RTPENGINE_PATCH_DIR)" && install -m 0644 "$(RTPENGINE_PATCH_105)" "$(RTPENGINE_PATCH_DIR)/105-kernel-7.3-kbuild-ccflags.patch"; fi)
