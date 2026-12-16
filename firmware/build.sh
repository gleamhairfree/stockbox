#!/bin/sh
# Build the StockBox firmware: RockPod at a pinned commit, plus the patches
# in firmware/patches/ (see firmware/README.md).
#
# usage: firmware/build.sh [TARGET] [WORKDIR]
#   TARGET   ipod6g     iPod classic 6G/7G (default)
#            ipodvideo  iPod video 5G/5.5G
#            sim        UI simulator for the iPod classic (needs SDL2)
#   WORKDIR  where the source tree goes       [default: ./stockbox-fw]
#
# The result is WORKDIR/build-TARGET/rockbox.zip, with all four StockBox themes
# inside: unzip it to the root of the iPod.  The simulator is installed in
# WORKDIR/build-sim (run ./rockboxui there).
#
# Hardware builds need Rockbox's ARM toolchain (arm-elf-eabi-gcc) on PATH;
# build it with tools/rockboxdev.sh from the source tree, choosing "a" (ARM).
set -e

ROCKPOD_URL=https://github.com/nuxcodes/rockpod.git
ROCKPOD_COMMIT=951d17c0575fbb61f3c585b5f0c3a0a941dcb10f

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
TARGET=${1:-ipod6g}
WORK=${2:-$PWD/stockbox-fw}
JOBS=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)

case $TARGET in
    ipod6g|6g)      TARGET=ipod6g;    TYPE=n ;;
    ipodvideo|5g)   TARGET=ipodvideo; TYPE=n ;;
    sim)            TYPE=s ;;
    *) echo "usage: $0 [ipod6g|ipodvideo|sim] [WORKDIR]"; exit 1 ;;
esac

# ---- source: RockPod at the pinned commit, then the StockBox patches ----
if [ ! -d "$WORK/.git" ]; then
    echo "== fetching RockPod $ROCKPOD_COMMIT"
    git init -q "$WORK"
    git -C "$WORK" remote add origin "$ROCKPOD_URL"
    git -C "$WORK" fetch -q --depth 1 origin "$ROCKPOD_COMMIT"
    git -C "$WORK" checkout -q -b stockbox FETCH_HEAD
fi
if [ "$(git -C "$WORK" rev-parse HEAD)" = "$ROCKPOD_COMMIT" ]; then
    echo "== applying StockBox patches"
    git -C "$WORK" -c user.name=StockBox -c user.email=stockbox@users.noreply.github.com \
        am -q --committer-date-is-author-date "$HERE"/patches/*.patch
elif ! git -C "$WORK" merge-base --is-ancestor "$ROCKPOD_COMMIT" HEAD 2>/dev/null; then
    echo "$WORK is not a StockBox source tree; pick another WORKDIR"; exit 1
fi

# ---- build ----
if [ "$TARGET" = sim ]; then
    BUILD=$WORK/build-sim
    CONF="--target=ipod6g --type=s"
else
    BUILD=$WORK/build-$TARGET
    CONF="--target=$TARGET --type=n"
    command -v arm-elf-eabi-gcc >/dev/null ||
        { echo "arm-elf-eabi-gcc not found: see the toolchain notes in firmware/README.md"; exit 1; }
    # Rockbox's own toolchain (GCC 9.5) is the one Rockbox recommends and the
    # one RockPod's releases are built with; other GCCs are untested.
    GCCVER=$(arm-elf-eabi-gcc -dumpversion)
    case $GCCVER in
        9.5.*) ;;
        *) if [ -z "$STOCKBOX_ANY_GCC" ]; then
               echo "arm-elf-eabi-gcc is $GCCVER, not 9.5: build Rockbox's toolchain with"
               echo "tools/rockboxdev.sh (see firmware/README.md).  STOCKBOX_ANY_GCC=1 overrides."
               exit 1
           fi ;;
    esac
fi
mkdir -p "$BUILD"
cd "$BUILD"
[ -f Makefile ] || ../tools/configure $CONF
echo "== building $TARGET ($JOBS jobs)"
make -j"$JOBS"

if [ "$TARGET" = sim ]; then
    make install
    cp -r "$REPO/.rockbox/." simdisk/.rockbox/
    echo "== done: cd $BUILD && ./rockboxui"
else
    make zip
    # add the themes; rockbox.zip already holds .rockbox/ at its root
    (cd "$REPO" && zip -q -r "$BUILD/rockbox.zip" .rockbox)
    echo "== done: $BUILD/rockbox.zip"
fi
