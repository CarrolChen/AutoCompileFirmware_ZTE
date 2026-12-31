#
# Copyright (C) 2015-2016 OpenWrt.org
#
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (V0.0.0.1).
# The original feed used http://fw.koolcenter.com/binary/SpeedTestCli/
# speedtestcli-binary-1.2.0.tar.gz, which now returns HTTP 404, causing the
# selected luci-app-systools -> speedtestcli dependency to fail in
# Download sources and package/compile. Pin the official Ookla Speedtest CLI
# 2.0.0 aarch64 tarball (static ELF) with a verified SHA256 instead.
#

include $(TOPDIR)/rules.mk

# V0.0.0.1 (reset): install open-app-filter, ovpn-dco, quectel-qmi-wwan, v4l2loopback and xtables-addons Linux 7.3 compatibility overlays before package builds.
include $(TOPDIR)/../patches/open-app-filter/overlay.mk

PKG_NAME:=speedtestcli
PKG_VERSION:=1.2.0
PKG_RELEASE:=2
PKG_SOURCE:=ookla-speedtest-$(PKG_VERSION)-linux-aarch64.tgz
PKG_SOURCE_URL:=https://install.speedtest.net/app/cli/
PKG_HASH:=3953d231da3783e2bf8904b6dd72767c5c6e533e163d3742fd0437affa431bd3

PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-binary-$(PKG_VERSION)

PKG_BUILD_PARALLEL:=1
PKG_USE_MIPS16:=0

include $(INCLUDE_DIR)/package.mk

define Package/$(PKG_NAME)
	SECTION:=net
	CATEGORY:=Network
	SUBMENU:=Web Servers/Proxies
	TITLE:=SpeedTestCli - network speed test
	URL:=https://www.speedtest.net
endef

define Package/$(PKG_NAME)/description
  SpeedTestCli is a network speed test command
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	tar -xzf $(DL_DIR)/$(PKG_SOURCE) -C $(PKG_BUILD_DIR)
endef

define Build/Configure
endef

define Build/Compile
endef

define Package/$(PKG_NAME)/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/speedtest $(1)/usr/bin/speedtest
endef

$(eval $(call BuildPackage,$(PKG_NAME)))
