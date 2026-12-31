#
# Copyright (C) 2021 ZeakyX
#
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (V0.0.0.1).
# Upstream feed Makefile retrieved its source through PKG_SOURCE_PROTO:=git and
# PKG_MIRROR_HASH, which failed in make download; pin the same commit via a
# codeload tarball with a verified SHA256 instead so the package builds offline.
# Run 84 根因修复：OpenWrt package.mk 直接把 Build/Compile 作为 recipe 展开，
# Build/Compile 内不能再使用 ifeq/endif（会被当作 shell 语句导致语法错误）；
# 同时去掉 UPX 压缩步骤，避免 host upx 路径/版本问题阻断 Go 二进制安装。
#

include $(TOPDIR)/rules.mk

PKG_NAME:=speedtest-web
PKG_VERSION:=1.1.5
PKG_RELEASE:=1

PKG_SOURCE:=speedtest-web-$(PKG_VERSION).tar.gz
PKG_SOURCE_URL:=https://codeload.github.com/ZeaKyX/speedtest-go/tar.gz/d8ccc31d3ae0ed2833691e3b8fc6fd1795d1ec13?
PKG_HASH:=3a0580be4d17a81abad8484436e33ceff38f8cbf4b2cd3cb6233353cb0691ce6
PKG_BUILD_DIR:=$(BUILD_DIR)/speedtest-go-d8ccc31d3ae0ed2833691e3b8fc6fd1795d1ec13

PKG_LICENSE:=LGPL-3.0
PKG_LICENSE_FILES:=LICENSE

PKG_BUILD_DEPENDS:=golang/host
PKG_BUILD_PARALLEL:=1
PKG_USE_MIPS16:=0

GO_PKG:=github.com/librespeed/speedtest
GO_PKG_LDFLAGS:=-s -w
GO_PKG_LDFLAGS_X:=main.VersionString=v$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk
include $(TOPDIR)/feeds/packages/lang/golang/golang-package.mk

define Package/speedtest-web
  SECTION:=net
  CATEGORY:=Network
  TITLE:=speedtest-web is a Openwrt package for speedtest-go, a Go backend for LibreSpeed
  URL:=https://github.com/librespeed/speedtest-go
  DEPENDS:=$(GO_ARCH_DEPENDS)
endef

define Package/speedtest-web/description
	speedtest-web is a Openwrt package for speedtest-go, a Go backend for LibreSpeed
endef

define Build/Compile
	$(call GoPackage/Build/Compile)
endef

define Package/speedtest-web/install
	$(call GoPackage/Package/Install/Bin,$(PKG_INSTALL_DIR))
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(GO_PKG_BUILD_BIN_DIR)/speedtest $(1)/usr/bin/$(PKG_NAME)
endef

$(eval $(call GoBinPackage,speedtest-web))
$(eval $(call BuildPackage,speedtest-web))
