# StockBox

A Rockbox theme for the iPod classic (6G/7G, 320×240) that looks like the
original iPod software. It comes in two variants that share their fonts and
artwork:

* **StockBox Classic**: the 2007 iPod classic interface. It has the silver
  title bar, blue gradient selection, an artwork pane beside the main menu,
  and the glossy Now Playing screen.
* **StockBox Modern**: a cleaner, Apple Music-style take. It has a large
  bold title, red icons, a light grey selection, thin separators and a big
  album cover on Now Playing.

StockBox also has an optional **firmware build** based on
[RockPod](https://github.com/nuxcodes/rockpod). It adds RockPod's features,
such as MFi digital audio, the rewritten Cover Flow and SSD power
management. It also adds an iPod-style Cover Flow album popup, themed to
match each variant.

| | StockBox Classic | StockBox Modern |
|---|---|---|
| Main menu | ![](docs/screenshots/classic-main.png) | ![](docs/screenshots/modern-main.png) |
| Now Playing | ![](docs/screenshots/classic-wps.png) | ![](docs/screenshots/modern-wps.png) |
| Cover Flow | ![](docs/screenshots/classic-coverflow.png) | ![](docs/screenshots/modern-coverflow.png) |
| Album popup | ![](docs/screenshots/classic-popup.png) | ![](docs/screenshots/modern-popup.png) |

*(Screenshots are from the Rockbox UI simulator, at the iPod's native
resolution. The albums are generated test tracks.)*

## Installing the theme

The theme works on its own with official Rockbox: release 4.0 and current
development builds. You do not need the StockBox firmware for it.

1. Connect the iPod and copy the `.rockbox` folder from this repository onto
   the root of the iPod. It merges with the `.rockbox` folder already there.
2. Eject the iPod. On the iPod, go to **Settings → Theme Settings → Browse
   Theme Files** and pick **StockBox-Classic** or **StockBox-Modern**.

It also fits the iPod video (5G/5.5G), which has the same screen size.

Notes:

* **Album art:** the artwork needs `cover.jpg` (or `folder.jpg`, or
  embedded art) in **baseline** JPEG, not progressive. Rockbox does not
  decode progressive JPEGs. About 500×500 is plenty.
* **Settings the theme sets:** list icons are on, using a blank icon set.
  The themes use them to decide where chevrons go. The scroll bar setting is
  off, because the skin draws its own.
* **Rockbox's own screens:** some screens, such as the equaliser,
  recording and plugins, are drawn by Rockbox itself and only take the
  theme's colours and fonts.

## StockBox firmware (optional)

`firmware/` builds RockPod with a few StockBox patches on top. See
[firmware/README.md](firmware/README.md) for how to build it and what each
patch does. Briefly:

* **Everything from RockPod**, except two features left out on purpose:
  dynamic album-art colours and Themify 2. RockPod's H.264 proof of
  concept is also left out. It is a diagnostic tool and does not play
  video.
* **Cover Flow follows the theme.** Status bar skins can recognise Cover
  Flow (`%cs` is 23). StockBox Classic gives it a black page with a dark
  title bar. StockBox Modern keeps it white. New theme settings set Cover
  Flow's colours and font.
* **The iPod album popup.** Hold Select on a cover to open a panel over
  the covers. It shows the album and artist in a gradient header, then
  each track with its length. Select plays the track. Holding Select
  again opens the usual context menu. The full-screen track list is still
  available: **PictureFlow Settings → Display → Track List**.

## Credits

* **[RockPod](https://github.com/nuxcodes/rockpod)** by Nux Li
  ([@nuxcodes](https://github.com/nuxcodes)), GPLv2. RockPod is the
  firmware the StockBox build is based on. It provides the MFi digital
  audio output, the iAP rewrite and its tests, the Cover Flow rewrite,
  power and SSD management, the rendering fixes and the iPod-style menus
  and keymaps. StockBox only themes and extends it. Please support and
  report firmware issues to RockPod first, unless the problem is in a
  StockBox patch.
* **[Rockbox](https://www.rockbox.org)** and its contributors, GPLv2.
* **Liberation Sans 2.1** (SIL OFL 1.1), by Red Hat and Google. The
  StockBox Sans fonts are made from it.
* RockPod's bundled **adwaitapod** theme is by
  [Dook](https://github.com/D0-0K/adwaitapod) (CC BY-SA). StockBox does not
  ship it. Get it complete, with its fonts, from
  [RockPod's v2.0 release](https://github.com/nuxcodes/rockpod/releases/tag/v2.0).

StockBox is a fan project and has no connection to Apple. "iPod" and "Cover
Flow" are used only to describe what the theme imitates. All of its artwork
is drawn by `tools/build_assets.py`, so it contains no Apple images.

## Licences

| Part | Licence |
|---|---|
| Skins, theme configs and artwork (`.rockbox/wps`, `.rockbox/themes`, `.rockbox/icons`) | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |
| StockBox Sans fonts (`.rockbox/fonts`) | [SIL OFL 1.1](LICENSES/OFL-1.1-StockBoxSans.txt) |
| Firmware patches and `firmware/build.sh` | [GPL v2](LICENSES/GPL-2.0.txt), like Rockbox and RockPod |
| Tools (`tools/`) | [MIT](LICENSES/MIT.txt) |

## Repository layout

```
.rockbox/            the theme, ready to copy to the iPod
firmware/            RockPod + StockBox patches, build script
tools/build_assets.py   draws every bitmap and converts the fonts
tools/sim/           simulator screenshot tests (see docs/TESTING.md)
docs/                testing notes and screenshots
```
