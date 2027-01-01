#!/usr/bin/env bash
# ============================================================
# 从第 2 阶段 ImageBuilder 封装快速组装单机型内存引导镜像
#
# 覆盖范围：configs/device_models_config.json 中全部 34 款机型
#   - zte/zx279133、zte/zx279132 共 33 款：组装 FIT 格式 initramfs.itb
#   - zx279128/generic 1 款（zte_zxhn-z500）：组装 legacy uImage 格式 initramfs.uImage
#
# 背景：
#   第 2 阶段已把内核、DTB、mkimage/mkits.sh 与全部 ipk 打入 ImageBuilder tar.zst；
#   第 3 阶段只做镜像组装，不再编译任何包。ImageBuilder 标准流程只产出
#   squashfs-sysupgrade.bin（以及少量机型默认没有 sysupgrade），不产出每机型内存引导镜像。
#
#   ZTE 33 款（分离 initramfs 模式）：
#     1) 把 IB 的最终 rootfs 树打成 cpio + xz；
#     2) 复用 IB 内预编译的 arm64 Image 和 image-<dts>.dtb；
#     3) 调用 IB 自带 scripts/mkits.sh + mkimage 生成 FIT initramfs.itb；
#        ZX279132（G7615/G7615A/HX5-FM1Pro 等）走与上游 fit-64bit 相同的 64 位地址改写。
#
#   ZX279128 Z500（内嵌 initramfs 模式）：
#     复用 IB 构建阶段预编译的 zImage-initramfs（内核已内嵌该机型 rootfs）与
#     image-zx279128s-zte-zxhn-z500.dtb，按上游 Build/uImage-ramboot-zx128 的
#     0x42800040 加载地址组装 legacy uImage。
#
# 用法：
#   scripts/build_initramfs_itb.sh \
#     --imagebuilder <已解包的 ImageBuilder 根目录> \
#     --outdir <该机型镜像输出目录> \
#     --slug <机型 slug，例如 zte_g7615av5>
# ============================================================
set -euo pipefail

IB=""
OUTDIR=""
SLUG=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --imagebuilder) IB="$2"; shift 2 ;;
    --outdir)       OUTDIR="$2"; shift 2 ;;
    --slug)         SLUG="$2"; shift 2 ;;
    *)
      echo "未知参数：$1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$IB" || -z "$OUTDIR" || -z "$SLUG" ]]; then
  echo "用法：$0 --imagebuilder <dir> --outdir <dir> --slug <slug>" >&2
  exit 2
fi

IB="$(cd "$IB" && pwd)"
mkdir -p "$OUTDIR"
OUTDIR="$(cd "$OUTDIR" && pwd)"

# 机型 DTS / FIT 配置名 / 是否 64 位 FIT 地址（与上游 fxfall/ZWRT master
# target/linux/zte/image 定义逐项对齐；设备 slug 与 configs/device_models_config.json 一致）
# 注意：每行保持两空格缩进，assemble-device action 通过 `^  ${SLUG})` 判断是否已映射。
MODE="FIT"
case "$SLUG" in
  # ---------- 已持有实机（第一批，7 款） ----------
  star_sg350h)
    DTS="zx279133-star-sg350h"; DTS_CONFIG="conf@00080002"; FIT64=0 ;;
  zte_f7005mv3)
    DTS="zx279133-zte-f7005mv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_g7615av5)
    DTS="zx279133-zte-g7615av5"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_f7615tv3)
    DTS="zx279133-zte-f7615tv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_g7715v5)
    DTS="zx279133-zte-g7715v5"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_g7615)
    # ZX279132 Syzygy 模板：U-Boot 2016.01 无条件按 2-cell 读取 load/entry
    DTS="zx279132-zte-g7615"; DTS_CONFIG="conf@132SG"; FIT64=1 ;;
  zte_g7615v2)
    DTS="zx279133-zte-g7615v2"; DTS_CONFIG="config-1"; FIT64=0 ;;
  # ---------- 未持有、未实机验证（第二批，27 款） ----------
  zte_zxslc-sr1010)
    DTS="zx279133-sr1010"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_zxslc-sr1010-max)
    DTS="zx279133-sr1010-max"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_zxslc-sr7420)
    DTS="zx279133-zte-sr7420"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_zxhn-z500)
    DTS="zx279128s-zte-zxhn-z500"; MODE="UIMAGE" ;;
  cmdc_hx5-9salite)
    DTS="zx279133-cmdc-hx5-9salite"; DTS_CONFIG="conf@00180491 conf@180491 conf@00180191 conf@180191 conf@133"; FIT64=0 ;;
  skyworth_sk-d840n)
    DTS="zx279133-skyworth-sk-d840n"; DTS_CONFIG="conf@133"; FIT64=0 ;;
  skyworth_sk-d840l)
    DTS="zx279133-skyworth-sk-d840l"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_f7005tv3)
    DTS="zx279133-zte-f7005tv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_f7015tv3)
    DTS="zx279133-zte-f7015tv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  skyworth_sk-d841n)
    DTS="zx279133-skyworth-sk-d841n"; DTS_CONFIG="conf@133"; FIT64=0 ;;
  zte_f7015mv3)
    DTS="zx279133-zte-f7015mv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_f7015uv3b)
    DTS="zx279133-zte-f7015uv3b"; DTS_CONFIG="config-1"; FIT64=0 ;;
  star_sg651h)
    DTS="zx279133-star-sg651h"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_f7615mv3)
    DTS="zx279133-zte-f7615mv3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  skyworth_sk-d847n)
    DTS="zx279133-skyworth-sk-d847n"; DTS_CONFIG="conf@133"; FIT64=0 ;;
  skyworth_sk-d849l)
    DTS="zx279133-skyworth-sk-d849l"; DTS_CONFIG="conf@133"; FIT64=0 ;;
  zte_g7615a)
    DTS="zx279132-zte-g7615a"; DTS_CONFIG="conf@132SG"; FIT64=1 ;;
  zte_f7615mv30)
    DTS="zx279133-zte-f7615mv30"; DTS_CONFIG="config-1"; FIT64=0 ;;
  zte_hx5_fm1pro)
    DTS="zx279132-zte-hx5-fm1pro"; DTS_CONFIG="conf@132SG"; FIT64=1 ;;
  cmdc_hx5-fm1pro)
    DTS="zx279132-cmdc-hx5-fm1pro"; DTS_CONFIG="conf@132SG"; FIT64=1 ;;
  zte_f7615uv3b)
    DTS="zx279133-zte-f7615uv3b"; DTS_CONFIG="config-1"; FIT64=0 ;;
  skyworth_sk-d849n-cu)
    DTS="zx279133-skyworth-d849n-cu"; DTS_CONFIG="config-1"; FIT64=0 ;;
  cmdc_dcmg150)
    DTS="zx279133-cmdc-dcmg150"; DTS_CONFIG="conf@02080002 conf@2080002 conf@00080002 conf@00180491 conf@180491 conf@00180191 conf@180191 conf@133"; FIT64=0 ;;
  cmcc_fxm6000)
    DTS="zx279133-cmcc-fxm6000"; DTS_CONFIG="conf@01080481 conf@1080481 conf@01080440 conf@1080440 conf@133"; FIT64=0 ;;
  zte_g7611v2)
    DTS="zx279133-zte-g7611v2"; DTS_CONFIG="config-1"; FIT64=0 ;;
  star_sg659hz)
    DTS="zx279133-star-sg659hz"; DTS_CONFIG="conf@00080009"; FIT64=0 ;;
  zte_g100s-17n3)
    DTS="zx279133-zte-g100s-17n3"; DTS_CONFIG="config-1"; FIT64=0 ;;
  *)
    echo "不支持的机型 slug：$SLUG（请同步更新 scripts/build_initramfs_itb.sh）" >&2
    exit 1
    ;;
esac

DTB_FILE="$(find "$IB/build_dir" -type f -name "image-${DTS}.dtb" | head -n1 || true)"
if [[ -z "$DTB_FILE" || ! -f "$DTB_FILE" ]]; then
  echo "找不到 DTB：image-${DTS}.dtb（ImageBuilder 目录：$IB）" >&2
  exit 1
fi
KDIR="$(dirname "$DTB_FILE")"

MKIMAGE="$IB/staging_dir/host/bin/mkimage"
if [[ ! -x "$MKIMAGE" ]]; then
  MKIMAGE="$(command -v mkimage || true)"
fi
if [[ -z "$MKIMAGE" || ! -x "$MKIMAGE" ]]; then
  echo "找不到 mkimage（主机需安装 u-boot-tools 或 IB 自带 host mkimage）" >&2
  exit 1
fi

DIST="$(sed -n 's/^CONFIG_VERSION_DIST="\([^"]*\)".*/\1/p' "$IB/.config" 2>/dev/null | head -n1 | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9' || true)"
if [[ -z "$DIST" ]]; then
  DIST="zwrt"
fi

# ============================================================
# ZX279128 Z500：内嵌 initramfs 的 legacy uImage
# ============================================================
if [[ "$MODE" == "UIMAGE" ]]; then
  RAMBOOT_ADDR="0x42800040"
  RAW_KERNEL="$(find "$IB/build_dir" -type f \( -name 'zImage-initramfs' -o -name 'zImage-initramfs.*' \) ! -name '*.debug' | sort | head -n1 || true)"
  if [[ -z "$RAW_KERNEL" || ! -s "$RAW_KERNEL" ]]; then
    echo "找不到预编译 initramfs 内核：${KDIR}/zImage-initramfs*" >&2
    echo "当前 KDIR 下的 kernel 文件：" >&2
    find "$KDIR" -maxdepth 1 -type f \( -name 'zImage*' -o -name 'Image*' \) -printf '%f\n' >&2 || true
    exit 1
  fi
  KVER="$(find "$IB/build_dir" -maxdepth 4 -type d -path '*/lib/modules/*' -printf '%f\n' 2>/dev/null | sort -V | tail -n1 || true)"
  [[ -z "$KVER" ]] && KVER="unknown"
  COMBINED="$KDIR/zImage-ramboot.${SLUG}"
  cat "$RAW_KERNEL" "$DTB_FILE" > "$COMBINED"
  OUT="$OUTDIR/${DIST}-zx279128-${SLUG}-initramfs.uImage"
  "$MKIMAGE" -A arm -O linux -T kernel -C none \
    -a "$RAMBOOT_ADDR" -e "$RAMBOOT_ADDR" \
    -n "ARM ZWRT Linux-${KVER}" \
    -d "$COMBINED" "$OUT.new"
  mv -f "$OUT.new" "$OUT"
  rm -f "$COMBINED"
  ls -lh "$OUT"
  exit 0
fi

# ============================================================
# ZTE ZX279133 / ZX279132：分离 initramfs 的 FIT initramfs.itb
# ============================================================
if ! grep -q '^CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y$' "$IB/.config"; then
  echo "ImageBuilder .config 未开启 CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE=y；" >&2
  echo "无法用预编译内核直接组装 initramfs，请检查 configs/my_shared.config 第 2 阶段配置。" >&2
  exit 1
fi

RAW_KERNEL="$KDIR/Image"
if [[ ! -f "$RAW_KERNEL" ]]; then
  echo "找不到预编译内核：$RAW_KERNEL" >&2
  exit 1
fi

ROOTFS_DIR="$(find "$IB/build_dir" -maxdepth 3 -type d -name 'root-*' | head -n1 || true)"
if [[ -z "$ROOTFS_DIR" || ! -d "$ROOTFS_DIR" ]]; then
  echo "找不到 ImageBuilder 最终 rootfs 目录（build_dir/target-*/root-*）" >&2
  exit 1
fi

KVER="$(find "$ROOTFS_DIR/lib/modules" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' 2>/dev/null | head -n1 || true)"
if [[ -z "$KVER" ]]; then
  echo "无法从 $ROOTFS_DIR/lib/modules 读取内核版本" >&2
  exit 1
fi

# 上游 Kernel/CompileImage/Initramfs 会把 generic other-files/init 放进 rootfs 作为 /init
INIT_SRC="$IB/target/linux/generic/other-files/init"
if [[ ! -f "$INIT_SRC" ]]; then
  echo "找不到 initramfs /init 模板：$INIT_SRC" >&2
  exit 1
fi
cp -f "$INIT_SRC" "$ROOTFS_DIR/init"
chmod 0755 "$ROOTFS_DIR/init"

CPIO_BIN="$IB/staging_dir/host/bin/cpio"
if [[ ! -x "$CPIO_BIN" ]]; then
  CPIO_BIN="$(command -v cpio || true)"
fi
if [[ -z "$CPIO_BIN" || ! -x "$CPIO_BIN" ]]; then
  echo "找不到 cpio（主机需安装 cpio 或 IB 自带 host cpio）" >&2
  exit 1
fi

INITRD_CPIO="$KDIR/initrd.${SLUG}.cpio"
INITRD_XZ="${INITRD_CPIO}.xz"
rm -f "$INITRD_CPIO" "$INITRD_XZ"
(
  cd "$ROOTFS_DIR"
  find . | LC_ALL=C sort | "$CPIO_BIN" --reproducible -o -H newc -R 0:0 > "$INITRD_CPIO"
)
xz -T0 -6 --check=crc32 -c "$INITRD_CPIO" > "$INITRD_XZ"
rm -f "$INITRD_CPIO"

KERNEL_GZ="$KDIR/Image.${SLUG}.gz"
gzip -9n -c "$RAW_KERNEL" > "$KERNEL_GZ"

ITS="$KDIR/initramfs.${SLUG}.its"
(
  cd "$IB"
  PATH="$IB/staging_dir/host/bin:$PATH" \
    sh "$IB/scripts/mkits.sh" \
      -D "$SLUG" \
      -o "$ITS" \
      -k "$KERNEL_GZ" \
      -C gzip \
      -d "$DTB_FILE" \
      -i "$INITRD_XZ" \
      -a 0x80200000 \
      -e 0x80200000 \
      -c "$DTS_CONFIG" \
      -A arm64 \
      -v "$KVER"
)

if [[ "$FIT64" == "1" ]]; then
  sed -i \
    -e 's/#address-cells = <1>;/#address-cells = <2>;/' \
    -e 's/load = <\([^>]*\)>;/load = <0x0 \1>;/' \
    -e 's/entry = <\([^>]*\)>;/entry = <0x0 \1>;/' \
    "$ITS"
fi

BOARD_PART="${DTS%%-*}"
OUT="$OUTDIR/${DIST}-zte-${BOARD_PART}-${SLUG}-initramfs.itb"

"$MKIMAGE" -f "$ITS" "$OUT.new"
mv -f "$OUT.new" "$OUT"
ls -lh "$OUT"
