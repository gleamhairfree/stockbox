# Testing StockBox

Each change to a skin is checked in three steps:

1. **checkwps**, the skin parser, run against both skins of each variant.
2. **The Rockbox UI simulator**, driven by a script that takes
   screenshots.
3. **A look at the result**, on contact sheets of those screenshots.

## Tools

* A Rockbox simulator for the iPod classic. Build it from any Rockbox tree
  with `tools/configure --target=ipod6g --type=s`, then run `make && make
  install`. `firmware/build.sh sim` builds the StockBox firmware one.
* `checkwps.ipod6g` (optional). Build it with `tools/configure
  --target=ipod6g --type=c`, then `make`.
* Xvfb, xdotool, ImageMagick and Python 3. On Debian or Ubuntu:
  `apt install xvfb xdotool imagemagick python3`.
* Test music. `tools/sim/make_music.py SIMDISK` writes four small
  fictitious albums of silent, tagged MP3s into `SIMDISK/Music`. It needs
  ffmpeg, Pillow and mutagen. Three albums have cover art and one has
  none. There is a long title, to test scrolling, and accented names, to
  test glyphs. Afterwards, run **Database → Initialize now** once in the
  simulator.

## Running

```sh
SIM=~/rockbox/build-sim CHECKWPS=~/rockbox/build-cw/checkwps.ipod6g \
    tools/sim/run_tests.sh StockBox-Classic            # every scenario
tools/sim/run_tests.sh StockBox-Modern coverflow       # just one
```

Each scenario does three things:

1. Copies `.rockbox/` into the simulator's disk and runs checkwps.
2. Makes the variant the active config, adding any extra lines the
   scenario needs.
3. Plays a key script and saves numbered screenshots, plus a contact sheet
   in `screenshots-test/VARIANT/`.

| Scenario | Covers |
|---|---|
| `tour` | Main menu, database browsing, Now Playing, volume, return to the menus |
| `edge` | Quick screen, shuffle and repeat-one icons, USB screen, low and empty battery, charging |
| `hold` | Hold switch icon in the menus and on Now Playing, repeat-all |
| `settings` | Settings menus, option lists, setting values without chevrons |
| `context` | Context menu (long Select), Show in Files |
| `scroll` | Long and short lists, so the scroll bar appears and disappears |
| `coverflow` | Cover Flow, the album popup (long Select), selection, title scrolling, the context menu from the popup, playing, short Select, back to the covers. Needs the StockBox firmware. |

Simulator keys: arrows are the wheel and Back/Forward, Return is Select
(hold it for a long press), Escape is Menu, Space is Play, `h` is the hold
switch and `u` plugs in USB.

## Skin rules learned the hard way

* **The text viewport of a list item comes last.** The list scroller reuses
  the geometry of the last viewport drawn for an item. If the chevron
  viewport comes after the text, long titles scroll in the chevron's box.
* **Graphics under text go in the backdrop layer (`%VB`).** Clearing a text
  line restores the backdrop, so anything drawn normally under text is
  wiped as soon as the text scrolls.
* **Hidden backdrop viewports leave holes.** When a `%VB` viewport is
  hidden, it is cleared to the background colour. It does not redraw what
  lay under it. So StockBox Classic's silver and Cover Flow title bars are
  never stacked: exactly one is shown. Drawing into the backdrop also
  doesn't reach the screen by itself. Empty viewports that appear together
  with the bar (`BarShow`, `CFShow`) copy it across.
* **`%LB` with a slider image.** The track drawn by `%LB` is shorter than
  the bar by the slider's height, and without `noborder` it gets a black
  frame. StockBox draws the track as an image in the backdrop layer and
  uses `noborder`.
* **Selected-state images must be opaque.** Alpha blends against the
  backdrop, not the selection bar. The `*_sel.bmp` images are pre-blended
  on the bar colour instead.
* **`%LI` needs list icons on.** The themes use a blank 1×32 icon set, so
  the icon index is available to decide where chevrons go. Rockbox draws
  no icon of its own.
* **Alternative versions share images by absolute path.** A skin looks for
  its images in the folder named after the skin file. StockBox-Classic-Light
  and StockBox-Modern-Split use `/.rockbox/wps/StockBox-…/name.bmp`
  instead, so the images aren't copied twice. An absolute path replaces
  the skin's folder, on Rockbox 4.0 and on current builds. checkwps runs on
  the host, where `/` is the host's root, so `run_tests.sh` points those
  paths at the simulator's disk before checking.
* **StockBox-Classic-Light.sbs is generated.** `tools/build_assets.py`
  writes it from StockBox-Classic.sbs, so edit Classic and rerun the tool.
* **Hold in the simulator turns the backlight off.** The `hold` scenario
  sets `backlight on button hold: on` so the screenshots aren't black.

## Known simulator quirk

Two simulators sometimes quit when the `edge` scenario plugs in USB while a
track plays:

* the Rockbox 4.0 simulator;
* the StockBox firmware simulator, which is based on Rockbox from February
  2026.

The run then stops after its third screenshot. The same scenario passes in
full on a current Rockbox development build, with the same theme. The
quit also doesn't happen when USB is plugged in by hand, or under gdb. So
it is a timing problem in the older simulators, not in the skins. Use a
current development simulator to check the USB and battery screens.

The `settings` scenario works out from the simulator binary whether it is
the StockBox firmware, which has Cover Flow first in the main menu, and
finds Settings accordingly.

## Before a release

* Run checkwps against both the latest Rockbox release and the development
  build.
* Run every scenario for both variants on the StockBox firmware simulator.
  Run `tour` on an official Rockbox simulator, to make sure the theme
  still works there.
* For firmware changes, run `cd apps/iap/test && make test-both`.
