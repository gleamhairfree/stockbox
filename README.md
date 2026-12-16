# StockBox

A Rockbox theme for the iPod classic (6G/7G, 320×240) that looks like the
original iPod software. It comes in two styles, each with an alternative
version, and all four share their fonts and artwork:

* **StockBox Classic**: the 2007 iPod classic interface. It has the silver
  title bar, blue gradient selection, a pane beside the main menu that
  follows the selection (album art for the music items, a big icon for
  Files, Playlists, Plugins, Shortcuts, Settings and System), and the glossy
  Now Playing screen.
* **StockBox Modern**: a cleaner, Apple Music-style take. It has a large
  bold title, red icons, a light grey selection, thin separators and a big
  album cover on Now Playing.

| Theme file | What it is |
|---|---|
| **StockBox-Classic** | Classic. On the StockBox firmware, Cover Flow is black under a dark title bar, as on the iPod. |
| **StockBox-Classic-Light** | Classic with a light Cover Flow: white page, silver title bar, white album popup. It's otherwise identical to Classic, and only differs inside Cover Flow. |
| **StockBox-Modern** | Modern, with the large centred cover on Now Playing. |
| **StockBox-Modern-Split** | Modern with a split Now Playing, modelled on the iPod classic's. The cover is on the left. On the right are the track number, the title, the artist in the accent red, the album and the year. |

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

| StockBox Classic-Light: Cover Flow and popup | StockBox Modern-Split: Now Playing |
|---|---|
| ![](docs/screenshots/classic-light-popup.png) | ![](docs/screenshots/modern-split-wps.png) |

*(Screenshots are from the Rockbox UI simulator, at the iPod's native
resolution. The albums are generated test tracks.)*

## Installing the theme

The theme works on its own with official Rockbox: release 4.0 and current
development builds. You do not need the StockBox firmware for it.

1. Connect the iPod and copy the `.rockbox` folder from this repository onto
   the root of the iPod. It merges with the `.rockbox` folder already there.
2. Eject the iPod. On the iPod, go to **Settings → Theme Settings → Browse
   Theme Files** and pick one of the four StockBox themes.

It also fits the iPod video (5G/5.5G), which has the same screen size.

Notes:

* **Album art:** the artwork needs `cover.jpg` (or `folder.jpg`, or
  embedded art) in **baseline** JPEG, not progressive. Rockbox does not
  decode progressive JPEGs. About 500×500 is plenty.
* **Settings the theme sets:** list icons are on, using a blank icon set.
  The themes use them to decide where chevrons go. The scroll bar setting is
  off, because the skin draws its own. Text that's too long scrolls
  smoothly: 1 pixel at a time, about 33 times a second (scroll speed 15,
  scroll step 1). Picking the theme replaces your own scroll settings; you
  can change them again under Settings → General Settings → Display →
  Scrolling.
* **Rockbox's own screens:** some screens, such as the equaliser,
  recording and plugins, are drawn by Rockbox itself and only take the
  theme's colours and fonts.
* **Changing the colours on the iPod:** this isn't possible with official
  Rockbox. Colours in the skins are fixed. Settings → Theme Settings →
  Colours only reaches the lists and screens that Rockbox draws itself, not
  the skin's lists or Now Playing. Most accents, such as the icons and the
  progress bars, are pictures, which Rockbox can't recolour. To change them,
  edit the `CL_…` and `MO_…` colour constants in `tools/build_assets.py`
  and the matching hex colours in the skin files,
  then run `python3 tools/build_assets.py`.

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
