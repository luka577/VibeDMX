# ⚡ VibeDMX Studio

A DMX512 lighting controller for Windows: control your lights in a 3D stage plan, build shows on a timeline, and sync to music.

**[⬇ Download VibeDMX.exe](https://github.com/luka577/VibeDMX/raw/main/VibeDMX.exe)** (Windows 10/11, no installation needed)

![3D stage plan with live light beams](docs/stage-plan.png)

## Features

- **3D stage plan:** build your stage with trusses, decks, a DJ booth, subwoofers and speaker tops. Click a light to control it and see the beams live.
- **Show builder:** put looks, a color per light, positions, effects and smoke on a timeline, accurate to 0.1 second. Several things can run at the same time.
- **Aim points:** pick a spot on stage and let your moving heads shine on it.
- **Fixture library:** almost 1,800 fixtures with their DMX modes and a 3D model for every type of light, plus a builder for your own.
- **Touch FX:** big touch buttons for strobe, blinder, blackout, smoke and other special effects, on top of whatever is running.
- **Live FX:** color, movement and beam effects, optionally synced to the BPM.
- **Music sync:** beat detection from your PC audio and colors from Spotify album art.
- **Live controls:** groups, scenes, flash pads, smoke buttons, master dimmer and blackout.

![Show builder with timeline](docs/show-builder.png)

![Fixture library](docs/fixture-library.png)

## Getting started

1. Download `VibeDMX.exe` and start it.
2. Connect your USB-DMX interface and click **Scan USB**. Supported: uDMX, Open DMX and Enttec DMX USB Pro.
3. Open **Fixture Studio**, search for your light, choose the same number of channels as on the light itself, and click **+ In show**.
4. Set your light to the DMX address the app shows.

**First time using uDMX?** Install the driver with [Zadig](https://zadig.akeo.ie): choose *Options > List All Devices*, select uDMX, pick `libusb-win32` and click *Install Driver*.

**Windows shows a warning?** The app isn't code-signed, so SmartScreen may block it. Click *More info > Run anyway*, or build it yourself from the source below.

**Updates:** VibeDMX looks for a new version when it opens. Under **⚙️ Settings** you can choose to install updates automatically or turn this off.

Your lights, scenes and shows are saved in `%APPDATA%\VibeDMX`. You can make or restore a backup under **⚙️ Settings**, where you'll also find the log file if something doesn't work.

## Build from source

```bat
pip install pywebview pyserial pyusb libusb-package pillow soundcard numpy pyinstaller
build.bat
```

| File | What it does |
|---|---|
| `app.py` | Window, USB-DMX output, music sync and updater |
| `ui.html` | The whole interface |
| `build.bat` | Builds `VibeDMX.exe` |

The interface has to run on the old Windows browser engine too, so `ui.html` uses ES5 JavaScript only.
