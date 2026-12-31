#
# Copyright (C) 2021 ZeakyX
#
# Local overlay for CarrolChen/AutoCompileFirmware_ZTE (V0.0.0.1).
# Upstream feed Makefile retrieved its source through PKG_SOURCE_PROTO:=git and
# PKG_MIRROR_HASH, which failed in make download; pin the same commit via a
# codeload tarball with a verified SHA256 instead so the package builds offline.
# OpenWrt package-feed host tools install under STAGING_DIR_HOSTPKG/bin (not
# STAGING_DIR_HOST/bin); resolve upx from hostpkg/PATH and depend on upx/host.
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

PKG_CONFIG_DEPENDS:= \
	CONFIG_SPEEDTEST_WEB_COMPRESS_GOPROXY \
	CONFIG_SPEEDTEST_WEB_COMPRESS_UPX

PKG_BUILD_DEPENDS:=golang/host upx/host
PKG_BUILD_PARALLEL:=1
PKG_USE_MIPS16:=0

GO_PKG:=github.com/librespeed/speedtest
GO_PKG_LDFLAGS:=-s -w
GO_PKG_LDFLAGS_X:=main.VersionString=v$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk
include $(TOPDIR)/feeds/packages/lang/golang/golang-package.mk

define Package/speedtest-web/config
config SPEEDTEST_WEB_COMPRESS_GOPROXY
	bool "Compiling with GOPROXY proxy"
	default n

config SPEEDTEST_WEB_COMPRESS_UPX
	bool "Compress executable files with UPX"
	default y
endef

ifeq ($(CONFIG_SPEEDTEST_WEB_COMPRESS_GOPROXY),y)
	export GO111MODULE=on
	export GOPROXY=https://goproxy.baidu.com
endif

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
ifeq ($(CONFIG_SPEEDTEST_WEB_COMPRESS_UPX),y)
	UPX_BIN=$$(for p in "$(STAGING_DIR_HOST)/bin/upx" "$(STAGING_DIR_HOSTPKG)/bin/upx" "$(STAGING_DIR_HOSTPKG)/usr/bin/upx"; do [ -x "$$p" ] && { echo "$$p"; break; }; done); \
	[ -n "$$UPX_BIN" ] || UPX_BIN=$$(command -v upx); \
	if [ -z "$$UPX_BIN" ]; then echo "ERROR: upx host binary not found (checked STAGING_DIR_HOST/STAGING_DIR_HOSTPKG/PATH)" >&2; exit 1; fi; \
	"$$UPX_BIN" --lzma --best $(GO_PKG_BUILD_BIN_DIR)/speedtest
endif
endef

define Package/speedtest-web/install
	$(call GoPackage/Package/Install/Bin,$(PKG_INSTALL_DIR))
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(GO_PKG_BUILD_BIN_DIR)/speedtest $(1)/usr/bin/$(PKG_NAME)
endef

$(eval $(call GoBinPackage,speedtest-web))
$(eval $(call BuildPackage,speedtest-web))
