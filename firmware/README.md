# StockBox firmware

The StockBox firmware is **[RockPod](https://github.com/nuxcodes/rockpod)**
with the five patches in `patches/` applied on top. RockPod is Nux Li's
Rockbox fork for the iPod classic and iPod video. The pinned RockPod commit
is `951d17c0575fbb61f3c585b5f0c3a0a941dcb10f` (2026-08-28). It is based on
upstream Rockbox `dd21a1d1d`.

You do not need this firmware to use the StockBox theme. It only adds
RockPod's features and the themed Cover Flow popup.

## What you get

From RockPod (unchanged):

* **MFi digital audio output** over the dock connector. This covers USB
  Audio Class source mode, iAP/IDPS authentication, iAP over USB HID and
  the Digital Audio Lingo. iPod classic only.
* **The iAP overhaul**, with its host-side conformance test suite
  (`apps/iap/test`).
* **The Cover Flow (PictureFlow) rewrite.** It has 7 slides, a status bar,
  theme colours, titles-only track lists and a faster animation.
* **SSD storage mode and power management** for iFlash-modded iPods.
* **UI rendering fixes**: the selection ghost, the scroll flash and
  flicker-free skin updates.
* **iPod-style navigation.** Cover Flow sits at the top of the main menu,
  database track lists show titles only, music videos are filtered out,
  Stop on Now Playing opens Cover Flow, a setting changes what Select does
  on Now Playing, and the keymaps are updated.

Left out on purpose:

* **Dynamic colors**, which tint skins and lists from the album art.
* **Themify 2** support, and the theme itself.
* **`h264_poc`**, a diagnostic plugin that pokes SoC power and clock
  registers. It does not play video.

Added by StockBox:

* Cover Flow reports its own screen to skins, `%cs` 23 (`ACTIVITY_COVERFLOW`).
  This lets the status bar change while Cover Flow is shown.
* New theme settings, which a theme's `.cfg` can set:

  ```
  cover flow colours: theme          # or "custom" to use the two below
  cover flow background color: 000000
  cover flow foreground color: FFFFFF
  cover flow font: /.rockbox/fonts/14-StockBoxSans-Bold14.fnt   # "-" = UI font
  ```

  You can also change them on the iPod: **Theme Settings → Colours →
  Cover Flow Colours**.
* **The album popup.** Holding Select on a cover opens the track list as a
  panel over the covers, like the iPod's. The header shows the album and
  artist in the selector gradient. Each row shows a track and its length.
  The selected title scrolls if it is long. Select plays the track.
  Holding Select inside the panel opens the context menu, and Menu closes
  the panel. To go back to RockPod's full-screen list, use **PictureFlow
  Settings → Display → Track List → Full Screen**.

## The patches

| Patch | What it does |
|---|---|
| `0001` | Removes dynamic colors, Themify 2 and `h264_poc`. It also restores upstream's status bar redraw when leaving Now Playing, which skins that draw into the backdrop layer need. |
| `0002`, `0003` | Let RockPod's iAP host tests build with GCC on Linux. The tests themselves are unchanged. |
| `0004` | Adds the Cover Flow skin screen, the colour and font settings and the album popup. Bumps the plugin API to 282, so you must update `rockbox.ipod` and `.rockbox/rocks` together. |
| `0005` | Makes Cover Flow's reflections fade smoothly. The fade now uses full precision and a fine ordered dither, so it no longer shows bands on the iPod's 16-bit screen. |

## Building

```sh
firmware/build.sh ipod6g       # iPod classic 6G/7G  -> stockbox-fw/build-ipod6g/rockbox.zip
firmware/build.sh ipodvideo    # iPod video 5G/5.5G  -> stockbox-fw/build-ipodvideo/rockbox.zip
firmware/build.sh sim          # UI simulator        -> stockbox-fw/build-sim/rockboxui
```

The script does the following:

1. Fetches the pinned RockPod commit into `stockbox-fw/`. Pass a second
   argument to use another folder.
2. Applies the patches with `git am`.
3. Configures and builds.
4. For hardware builds, adds all four StockBox themes to `rockbox.zip`.

Run it again to rebuild incrementally.

**Toolchain.** Hardware builds need Rockbox's `arm-elf-eabi-gcc` 9.5, the
compiler RockPod's releases use. Build it from the source tree with
`tools/rockboxdev.sh`, choosing `a`, and put its `bin` folder on your
`PATH`. Other GCC versions are untested with Rockbox, so `build.sh`
refuses them (`STOCKBOX_ANY_GCC=1` overrides). The simulator needs a host compiler and SDL2
development files.

**Installing.** These steps assume the iPod already runs Rockbox, with its
bootloader installed.

1. Back up the `.rockbox` folder.
2. Unzip `rockbox.zip` onto the root of the iPod.
3. Eject the iPod and reboot it.

## How this was tested

| Check | What was run | Result |
|---|---|---|
| Build | Simulator, `ipod6g` and `ipodvideo` (`make zip`) | All build. Only warnings that RockPod or upstream already had. |
| iAP host suites (`cd apps/iap/test && make test-both`) | `ipod6g` | 275 cases, 64,050 checks |
| | `ipodvideo` | 288 cases, 66,616 checks |
| | HID | 23 cases, 1,621 checks, both targets |
| | e2e | 11 cases, 109 checks, both targets |
| | UART | 14 cases, 67 checks |
| `firmware/build.sh` | `sim` and `ipod6g`, from a fresh fetch | Both build. `rockbox.zip` includes the themes. |
| Simulator screenshots (`tools/sim/run_tests.sh`) | Both themes, every scenario, with Cover Flow, the popup, its scrolling, the context menu and the Track List setting | All screens drawn correctly, except `edge` (see below) |

The `edge` scenario stops when it plugs in USB, in this simulator as in
the Rockbox 4.0 one. It passes on a current Rockbox simulator. See
[docs/TESTING.md](../docs/TESTING.md#known-simulator-quirk).

All iAP suites finished with 0 failures.

**Use the build for your model.** `ipod6g` is for the iPod classic
(6G/6.5G/7G), `ipodvideo` for the iPod video (5G/5.5G). The Rockbox
bootloader refuses the other model's `rockbox.ipod` with **"Bad checksum"**,
because the checksum includes a model number. The bootloader's own screen
says which iPod it is: the iPod video's prints an "IPOD version" line.

**Limitations.** The firmware is built with Rockbox's own toolchain (GCC
9.5.0), like RockPod's releases, and has **not yet been confirmed on a real
iPod**. MFi audio, SSD mode and power management can only be tested
on hardware, so they are only known to compile and to pass RockPod's
host-side tests. For those features, RockPod's own releases are the tested
reference.
