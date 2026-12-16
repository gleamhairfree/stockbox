#!/bin/sh
# Screenshot test runs of a StockBox variant in the Rockbox UI simulator.
#
# usage: tools/sim/run_tests.sh VARIANT [SCENARIO...]
#   VARIANT   StockBox-Classic, StockBox-Classic-Light or StockBox-Modern
#   SCENARIO  tour edge hold settings context scroll coverflow  (default: all)
#
# environment:
#   SIM       simulator build directory (holds rockboxui and simdisk/)   [required]
#   CHECKWPS  checkwps binary for the target (e.g. checkwps.ipod6g)        [optional]
#   OUT       where screenshots go                         [default: ./screenshots-test]
#
# Needs Xvfb, xdotool, ImageMagick and python3.  See docs/TESTING.md.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
VARIANT=${1:?usage: run_tests.sh VARIANT [SCENARIO...]}
shift
SIM=${SIM:?set SIM to the simulator build directory}
OUT=${OUT:-$PWD/screenshots-test}
DISK=$SIM/simdisk
[ -f "$REPO/.rockbox/themes/$VARIANT.cfg" ] || { echo "no such variant: $VARIANT"; exit 1; }
[ $# -gt 0 ] || set -- tour edge hold settings context scroll coverflow

# The StockBox (RockPod) firmware puts Cover Flow first in the main menu,
# which moves Settings from the 4th entry to the 2nd from the bottom.
if grep -q "Cover Flow" "$SIM/rockboxui"; then TO_SETTINGS='k:Up*2'; else TO_SETTINGS='k:Down*3'; fi

# copy the theme in, lint it, make it the active configuration (plus extra lines)
deploy() {
    cp -r "$REPO/.rockbox/." "$DISK/.rockbox/"
    if [ -n "$CHECKWPS" ]; then
        # the skins the config names; checkwps runs on the host, so images
        # given by absolute path (/.rockbox/...) are pointed at the sim disk
        (cd "$DISK" && for f in $(sed -n 's#^\(wps\|sbs\): /##p' "$REPO/.rockbox/themes/$VARIANT.cfg"); do
            c=$f
            if grep -q ',/\.rockbox/' "$f"; then
                c=$(dirname "$f")/.checkwps-$(basename "$f")
                sed "s#,/\.rockbox/#,$DISK/.rockbox/#g" "$f" > "$c"
            fi
            "$CHECKWPS" "$c" 2>&1 | grep -q "parsed OK" || { echo "checkwps FAILED: $f"; "$CHECKWPS" "$c"; exit 1; }
            [ "$c" = "$f" ] || rm -f "$c"
        done)
    fi
    grep -v '^#' "$REPO/.rockbox/themes/$VARIANT.cfg" > "$DISK/.rockbox/config.cfg"
    printf '%s' "$1" >> "$DISK/.rockbox/config.cfg"
}

# run NAME EXTRA_CONFIG SECONDS SCRIPT
run() {
    name=$1; deploy "$2"
    dir=$OUT/$VARIANT/$name
    rm -rf "$dir"
    timeout "$3" python3 "$HERE/simrun.py" "$SIM" "$dir" "$4" || echo "($name: simulator run ended with $?)"
    n=$(ls "$dir"/*.png 2>/dev/null | wc -l)
    if [ "$n" -eq 0 ]; then
        echo "$name: FAILED, no screenshots (see $dir/sim.log)"; return 0
    fi
    (cd "$dir" && montage -mode concatenate -tile 4x ./*.png "../${name}_sheet.png")
    echo "$name: $n screenshots -> $OUT/$VARIANT/${name}_sheet.png"
}

# Simulator keys (iPod): Up/Down scroll, Return select, Escape menu (hold: quickscreen),
# Left/Right back/forward, space play, h hold switch, u USB cable.
for s in "$@"; do case $s in
tour) run tour "" 170 \
'w:1;s:01_main;k:Down;s:02_main_db;k:Return;w:1;s:03_db_root;k:Down;k:Return;w:1;s:04_artists;k:Down*4;k:Return;w:1;s:05_albums;k:Return;w:1;s:06_tracks;k:Down*3;s:07_tracks_sel;k:Return;w:2.5;s:08_wps;w:2;s:09_wps_later;k:Up*3;w:0.4;s:10_wps_volume;w:2;k:Escape;w:1;s:11_back_list;k:Escape*4;w:1;s:12_main_playing' ;;
edge) run edge "shuffle: on
repeat: one
" 230 \
'w:1;h:Escape:1.2;w:0.8;s:01_quickscreen;k:Escape;w:1;k:Down;k:Return;w:1;k:Down;k:Return;w:1;k:Down*4;k:Return;w:1;k:Return;w:1;k:Return;w:2.5;s:02_wps_shuffle_repeat1;h:Escape:1.2;w:0.8;s:03_wps_quickscreen;k:Escape;w:1;k:u;w:2;s:04_usb;k:u;w:3;s:05_after_usb;w:60;s:06_battery_low;w:22;s:07_battery_empty;w:10;s:08_charging;w:20;s:09_charging2' ;;
hold) run hold "backlight on button hold: on
repeat: all
" 100 \
'w:1;k:h;w:1;s:01_hold_menu;k:h;w:0.5;k:Down;k:Return;w:1;k:Down;k:Return;w:1;k:Down*4;k:Return;w:1;k:Return;w:1;k:Return;w:2.5;s:02_wps_repeat_all;k:h;w:1;s:03_wps_hold;k:h' ;;
settings) run settings "" 90 \
'w:1;'"$TO_SETTINGS"';k:Return;w:1;s:01_settings;k:Down;k:Return;w:1;s:02_playback;k:Return;w:1;s:03_option;k:Left;w:0.6;k:Left;w:0.6;k:Up;k:Return;w:1;s:04_sound;k:Down*3;k:Return;w:1;s:05_setting_list' ;;
context) run context "" 80 \
'w:1;k:Down;k:Return;w:1;k:Down;k:Return;w:1;k:Down*4;k:Return;w:1;k:Return;w:1;k:Down;h:Return:1.5;w:1;s:01_context;k:Down*3;k:Return;w:1;s:02_show_in_files' ;;
scroll) run scroll "" 60 \
'w:1;k:Up*2;k:Return;w:1;s:01_system;k:Return;w:1;s:02_long_list;k:Down*12;w:0.5;s:03_long_list_end;k:Left;w:1;s:04_short_list;k:Left;w:1;s:05_main' ;;
coverflow) run coverflow "" 150 \
'w:1;k:Return;w:12;s:01_coverflow;k:Down;w:1.5;s:02_next_album;h:Return:1.5;w:2;s:03_popup;k:Down*2;w:0.5;s:04_popup_sel;w:3;s:05_popup_scroll;h:Return:1.5;w:1;s:06_popup_menu;k:Escape;w:1;k:Return;w:2.5;s:07_playing;k:Escape;w:1.5;s:08_back;k:Down*2;w:1.5;k:Return;w:2;s:09_short_select;k:Escape;w:1.5;s:10_covers_again' ;;
*) echo "unknown scenario: $s"; exit 1 ;;
esac; done
